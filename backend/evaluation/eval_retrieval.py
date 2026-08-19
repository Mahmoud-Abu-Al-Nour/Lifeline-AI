"""
eval_retrieval.py
=================
Lifeline AI — Retrieval Evaluation Script

PURPOSE:
  Measure current retrieval quality WITHOUT modifying production parameters.
  This is a measurement-only script. DOES NOT change production behavior.

HOW IT WORKS:
  1. Loads eval_dataset.json (75 structured questions)
  2. For each IN_SCOPE question, queries the internal eval endpoint:
       POST /api/v1/internal/eval_retrieve
     which uses the EXISTING BGE embedding + Qdrant (no LLM, no scope guard)
  3. Evaluates at K = 3, 5, 8, 10
  4. Computes Precision@K using section+page ground truth (no LLM)
  5. Compares 3 retrieval strategies
  6. Outputs category-level + overall results + failure analysis

GROUND TRUTH:
  A retrieved chunk is RELEVANT if:
    - its section == item's expected_section (case-insensitive), OR
    - its page is in item's expected_pages
  No LLM is involved in relevance judgment.

SAFETY: Does NOT ingest evaluation data. Does NOT modify production K.
"""

import json
import sys
import os
import time
import statistics
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from typing import Optional

EVAL_ENDPOINT = "http://localhost:8000/api/v1/internal/eval_retrieve"
EVAL_DATASET_PATH = os.path.join(os.path.dirname(__file__), "eval_dataset.json")
RESULTS_PATH = os.path.join(os.path.dirname(__file__), "eval_results.json")
REPORT_PATH = os.path.join(os.path.dirname(__file__), "eval_report.md")

K_VALUES = [3, 5, 8, 10]
PRODUCTION_K = 5  # for reference — not changed here

MODEL_NAME = "BAAI/bge-small-en-v1.5"
COLLECTION_NAME = "lifeline_first_aid_knowledge"


# ---------------------------------------------------------------------------
# Query the internal eval endpoint
# ---------------------------------------------------------------------------

def query_eval_endpoint(question: str, k: int) -> Optional[list]:
    """
    Call the internal eval endpoint and return list of chunk dicts.
    Returns None on connection error.
    """
    body = json.dumps({"query": question, "k": k}).encode("utf-8")
    req = urllib.request.Request(
        EVAL_ENDPOINT,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
            return data.get("chunks", [])
    except urllib.error.URLError as e:
        print(f"    ERROR: Could not reach eval endpoint: {e}")
        return None
    except Exception as e:
        print(f"    ERROR: Eval endpoint error: {e}")
        return None


# ---------------------------------------------------------------------------
# Relevance judgment (section + page matching — no LLM)
# ---------------------------------------------------------------------------

def is_relevant(chunk: dict, item: dict) -> bool:
    """
    A chunk is relevant to an evaluation item if:
      - chunk's section matches item's expected_section (case-insensitive), OR
      - chunk's page is in item's expected_pages
    
    For OUT_OF_SCOPE items: always False.
    """
    if item["scope"] == "OUT_OF_SCOPE":
        return False
    
    expected_section = item.get("expected_section") or ""
    expected_pages = set(item.get("expected_pages", []))
    
    chunk_section = (chunk.get("section") or "").strip()
    chunk_page = chunk.get("page")
    
    if expected_section and chunk_section:
        if chunk_section.lower() == expected_section.lower():
            return True
    
    if chunk_page is not None and chunk_page in expected_pages:
        return True
    
    return False


def precision_at_k(chunks: list, item: dict, k: int) -> float:
    """Precision@K = relevant_in_top_k / k."""
    top_k = chunks[:k]
    if not top_k:
        return 0.0
    relevant = sum(1 for c in top_k if is_relevant(c, item))
    return relevant / k


# ---------------------------------------------------------------------------
# Retrieval strategy variants (experimental, at K=5 only)
# ---------------------------------------------------------------------------

def strategy_baseline(chunks: list) -> list:
    """Current production strategy: pure top-K cosine similarity."""
    return chunks


def strategy_threshold(chunks: list, min_score: float = 0.55) -> list:
    """Experimental: filter by similarity score threshold."""
    return [c for c in chunks if c.get("score", 0) >= min_score]


def strategy_scope_filter(chunks: list, scope: str = "clinical") -> list:
    """Experimental: filter by scope metadata."""
    return [c for c in chunks if c.get("scope") == scope]


# ---------------------------------------------------------------------------
# Main evaluation
# ---------------------------------------------------------------------------

@dataclass
class ItemResult:
    item_id: str
    question: str
    category: str
    scope: str
    k_results: dict = field(default_factory=dict)
    failure_modes: list = field(default_factory=list)
    retrieval_times_ms: list = field(default_factory=list)


def run_evaluation():
    print("=" * 70)
    print("LIFELINE AI — RETRIEVAL EVALUATION")
    print("=" * 70)
    print()
    
    # Check endpoint
    test = query_eval_endpoint("bleeding test", 1)
    if test is None:
        print("ERROR: Cannot reach internal eval endpoint at:")
        print(f"  {EVAL_ENDPOINT}")
        print()
        print("Ensure uvicorn is running (python -m uvicorn main:app --reload)")
        print("and that the eval endpoint is registered in api/main.py")
        sys.exit(1)
    print(f"Eval endpoint reachable. Test retrieval returned {len(test)} chunk(s).")
    print()
    
    # Load dataset
    with open(EVAL_DATASET_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)
    
    in_scope = [d for d in dataset if d["scope"] == "IN_SCOPE"]
    out_scope = [d for d in dataset if d["scope"] == "OUT_OF_SCOPE"]
    uncertain = [d for d in dataset if d["scope"] == "UNCERTAIN"]
    
    print(f"Dataset: {len(dataset)} items  |  IN_SCOPE: {len(in_scope)}  |  OUT_OF_SCOPE: {len(out_scope)}  |  UNCERTAIN: {len(uncertain)}")
    print(f"Evaluating {len(in_scope)} IN_SCOPE items across K = {K_VALUES}")
    print()
    
    results = []
    
    for i, item in enumerate(in_scope):
        print(f"[{i+1:02d}/{len(in_scope)}] {item['id']} — {item['question'][:60]}...")
        
        # Retrieve at max K (single HTTP call)
        max_k = max(K_VALUES)
        t0 = time.perf_counter()
        chunks = query_eval_endpoint(item["question"], max_k)
        t1 = time.perf_counter()
        
        if chunks is None:
            print(f"  SKIP — retrieval failed")
            continue
        
        retrieval_ms = round((t1 - t0) * 1000, 1)
        
        item_result = ItemResult(
            item_id=item["id"],
            question=item["question"],
            category=item["category"],
            scope=item["scope"],
            retrieval_times_ms=[retrieval_ms],
        )
        
        # Evaluate at each K
        for k in K_VALUES:
            top_k = chunks[:k]
            p_base = precision_at_k(chunks, item, k)
            
            # Experimental strategies (K=5 only)
            p_thresh = p_scope_filt = None
            if k == 5:
                thresh_chunks = strategy_threshold(chunks)
                p_thresh = precision_at_k(thresh_chunks, item, min(k, max(len(thresh_chunks), 1)))
                scope_chunks = strategy_scope_filter(chunks)
                p_scope_filt = precision_at_k(scope_chunks, item, min(k, max(len(scope_chunks), 1)))
            
            retrieved_sections = [c.get("section", "") for c in top_k]
            retrieved_pages = [c.get("page") for c in top_k]
            scores = [round(c.get("score", 0), 4) for c in top_k]
            rel_count = sum(1 for c in top_k if is_relevant(c, item))
            
            item_result.k_results[k] = {
                "precision_baseline": round(p_base, 4),
                "precision_threshold_0.55": round(p_thresh, 4) if p_thresh is not None else None,
                "precision_scope_filter": round(p_scope_filt, 4) if p_scope_filt is not None else None,
                "relevant_count": rel_count,
                "retrieved_sections": retrieved_sections,
                "retrieved_pages": retrieved_pages,
                "scores": scores,
            }
        
        # Failure mode detection (at K=5)
        p5 = item_result.k_results.get(5, {}).get("precision_baseline", 0.0)
        expected_section = item.get("expected_section", "")
        expected_pages = set(item.get("expected_pages", []))
        retrieved_sections_set = set(c.get("section", "") for c in chunks[:5])
        retrieved_pages_set = set(c.get("page") for c in chunks[:5])
        
        failure_mode = None
        if p5 < 0.4:
            # Check if section appears anywhere in top-10
            section_anywhere = any(
                (c.get("section") or "").lower() == expected_section.lower()
                for c in chunks[:10]
            )
            page_in_top10 = bool(expected_pages & set(c.get("page") for c in chunks[:10]))
            
            if expected_section and expected_section not in retrieved_sections_set and not section_anywhere:
                failure_mode = {
                    "type": "section_miss",
                    "detail": f"Section '{expected_section}' not in top-10. Retrieved: {list(retrieved_sections_set)[:3]}",
                }
            elif section_anywhere and p5 == 0.0:
                failure_mode = {
                    "type": "rank_too_low",
                    "detail": f"Relevant section '{expected_section}' found beyond top-5. Top-5 scores: {item_result.k_results[5]['scores']}",
                }
            elif retrieved_sections_set & {expected_section} and not (expected_pages & retrieved_pages_set):
                failure_mode = {
                    "type": "page_mismatch",
                    "detail": f"Section '{expected_section}' retrieved but pages {retrieved_pages_set} not in expected {expected_pages}",
                }
            else:
                failure_mode = {
                    "type": "low_precision",
                    "detail": f"P@5={p5:.2f}. Expected section: '{expected_section}'. Retrieved: {list(retrieved_sections_set)[:4]}",
                }
        
        if failure_mode:
            item_result.failure_modes = [failure_mode]
        
        results.append(item_result)
        
        status = "OK" if p5 >= 0.6 else ("WARN" if p5 >= 0.2 else "MISS")
        print(f"  P@5={p5:.2f} [{status}] | {retrieval_ms:.0f}ms | sections: {list(retrieved_sections_set)[:3]}")
    
    # ----------------------------------------------------------------
    # Aggregate metrics
    # ----------------------------------------------------------------
    print()
    print("=" * 70)
    print("PRECISION@K RESULTS")
    print("=" * 70)
    
    overall_precision = {}
    for k in K_VALUES:
        precs = [r.k_results[k]["precision_baseline"] for r in results if k in r.k_results]
        overall_precision[k] = round(statistics.mean(precs), 4) if precs else 0.0
    
    # Category-level
    category_precision = {}
    categories = sorted(set(r.category for r in results))
    for cat in categories:
        cat_results = [r for r in results if r.category == cat]
        cat_prec = {}
        for k in K_VALUES:
            precs = [r.k_results[k]["precision_baseline"] for r in cat_results if k in r.k_results]
            cat_prec[k] = round(statistics.mean(precs), 4) if precs else 0.0
        category_precision[cat] = cat_prec
    
    # Strategy comparison at K=5
    p5_b = [r.k_results[5]["precision_baseline"] for r in results if 5 in r.k_results]
    p5_t = [r.k_results[5]["precision_threshold_0.55"] for r in results if 5 in r.k_results and r.k_results[5]["precision_threshold_0.55"] is not None]
    p5_s = [r.k_results[5]["precision_scope_filter"] for r in results if 5 in r.k_results and r.k_results[5]["precision_scope_filter"] is not None]
    
    strategy_comparison = {
        "A_baseline_top5_no_threshold": round(statistics.mean(p5_b), 4) if p5_b else None,
        "B_top5_with_score_threshold_0.55": round(statistics.mean(p5_t), 4) if p5_t else None,
        "C_top5_clinical_scope_filter": round(statistics.mean(p5_s), 4) if p5_s else None,
    }
    
    # Average retrieval time
    all_times = [t for r in results for t in r.retrieval_times_ms]
    avg_retrieval_ms = round(statistics.mean(all_times), 1) if all_times else 0
    
    # Print category results
    print()
    print("CATEGORY RESULTS:")
    for cat, prec in category_precision.items():
        print(f"\n  {cat}:")
        for k in K_VALUES:
            bar = "=" * int(prec[k] * 20)
            print(f"    P@{k:<2} = {prec[k]:.4f}  [{bar:<20}]")
    
    print()
    print("OVERALL (IN_SCOPE items):")
    for k in K_VALUES:
        bar = "=" * int(overall_precision[k] * 20)
        print(f"  P@{k:<2} = {overall_precision[k]:.4f}  [{bar:<20}]  ({overall_precision[k]*100:.1f}%)")
    
    print()
    print("RETRIEVAL STRATEGY COMPARISON (K=5):")
    for s, v in strategy_comparison.items():
        if v is not None:
            print(f"  {s}: {v:.4f} ({v*100:.1f}%)")
    
    print()
    print(f"AVERAGE RETRIEVAL TIME: {avg_retrieval_ms}ms")
    
    # Failures
    all_failures = [
        {"item_id": r.item_id, "category": r.category, "question": r.question[:70], **f}
        for r in results for f in r.failure_modes
    ]
    failure_types = {}
    for f in all_failures:
        failure_types[f.get("type", "unknown")] = failure_types.get(f.get("type", "unknown"), 0) + 1
    
    print()
    print(f"FAILURE SUMMARY ({len(all_failures)} items with P@5 < 0.4):")
    for ft, c in sorted(failure_types.items(), key=lambda x: -x[1]):
        print(f"  {ft}: {c}")
    
    if all_failures:
        print()
        print("FAILURE DETAILS:")
        for f in all_failures:
            print(f"  {f['item_id']} [{f['category']}]: {f['question']}")
            print(f"    -> {f.get('type')}: {f.get('detail', '')[:120]}")
    
    # ----------------------------------------------------------------
    # Save results
    # ----------------------------------------------------------------
    results_data = {
        "metadata": {
            "embedding_model": MODEL_NAME,
            "collection": COLLECTION_NAME,
            "production_k": PRODUCTION_K,
            "k_values_evaluated": K_VALUES,
            "total_in_scope_items": len(in_scope),
            "items_evaluated": len(results),
            "relevance_method": "section_name_AND_page_matching_no_llm",
            "avg_retrieval_time_ms": avg_retrieval_ms,
            "current_retrieval_strategy": "pure_cosine_similarity_top_k",
        },
        "overall_precision": {str(k): v for k, v in overall_precision.items()},
        "category_precision": {cat: {str(k): v for k, v in prec.items()} for cat, prec in category_precision.items()},
        "strategy_comparison_at_k5": strategy_comparison,
        "failure_summary": failure_types,
        "failures": all_failures,
        "item_results": [
            {
                "id": r.item_id,
                "question": r.question,
                "category": r.category,
                "scope": r.scope,
                "k_results": {str(k): v for k, v in r.k_results.items()},
                "failure_modes": r.failure_modes,
                "retrieval_times_ms": r.retrieval_times_ms,
            }
            for r in results
        ],
    }
    
    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(results_data, f, indent=2, ensure_ascii=False)
    
    _write_markdown_report(results_data, overall_precision, category_precision, strategy_comparison, all_failures)
    
    print()
    print(f"Results JSON: {RESULTS_PATH}")
    print(f"Report MD:   {REPORT_PATH}")
    print()
    print("=" * 70)
    print("EVALUATION COMPLETE — PRODUCTION PARAMETERS UNCHANGED")
    print("=" * 70)
    
    return results_data


def _write_markdown_report(data, overall, cat_prec, strategy, failures):
    md = data["metadata"]
    lines = [
        "# Lifeline AI — Retrieval Evaluation Report",
        "",
        "## Configuration",
        f"| Parameter | Value |",
        f"|-----------|-------|",
        f"| Embedding Model | `{md['embedding_model']}` |",
        f"| Collection | `{md['collection']}` |",
        f"| Production K | `{md['production_k']}` |",
        f"| K Values Evaluated | `{md['k_values_evaluated']}` |",
        f"| Relevance Method | `{md['relevance_method']}` |",
        f"| IN_SCOPE Items | `{md['total_in_scope_items']}` |",
        f"| Items Evaluated | `{md['items_evaluated']}` |",
        f"| Avg Retrieval Time | `{md['avg_retrieval_time_ms']}ms` |",
        f"| Current Strategy | `{md['current_retrieval_strategy']}` |",
        "",
        "## Overall Precision@K (IN_SCOPE items)",
        "",
        "| K | Precision@K | % |",
        "|---|-------------|---|",
    ]
    for k_str, p in sorted(overall.items()):
        lines.append(f"| {k_str} | {p:.4f} | {p*100:.1f}% |")
    
    lines += [
        "",
        "## Category-Level Results",
        "",
        "| Category | P@3 | P@5 | P@8 | P@10 |",
        "|----------|-----|-----|-----|------|",
    ]
    for cat in sorted(cat_prec.keys()):
        prec = cat_prec[cat]
        lines.append(f"| {cat} | {prec[3]:.3f} | {prec[5]:.3f} | {prec[8]:.3f} | {prec[10]:.3f} |")
    
    lines += [
        "",
        "## Retrieval Strategy Comparison (K=5)",
        "",
        "| Strategy | P@5 | % |",
        "|----------|-----|---|",
    ]
    for s, v in strategy.items():
        if v is not None:
            lines.append(f"| {s} | {v:.4f} | {v*100:.1f}% |")
        else:
            lines.append(f"| {s} | N/A | N/A |")
    
    lines += [
        "",
        "## Failure Mode Summary",
        "",
        "| Failure Type | Count |",
        "|--------------|-------|",
    ]
    for ft in data.get("failure_summary", {}):
        c = data["failure_summary"][ft]
        lines.append(f"| `{ft}` | {c} |")
    
    lines += ["", "## Notable Failures (P@5 < 0.4)", ""]
    for f in failures[:15]:
        lines.append(f"- **{f['item_id']}** [{f['category']}]: {f['question']}")
        lines.append(f"  - Type: `{f.get('type')}` — {f.get('detail', '')[:100]}")
        lines.append("")
    
    lines += [
        "",
        "---",
        "> Ground truth uses **section-name and page matching** from the evaluation dataset.",
        "> No LLM was used to evaluate retrieval relevance.",
        "> Production parameters were NOT changed.",
    ]
    
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    run_evaluation()
