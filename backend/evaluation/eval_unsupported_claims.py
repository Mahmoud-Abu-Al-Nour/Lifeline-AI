"""
eval_unsupported_claims.py
---------------------------
Guardrail 3 — Full Evaluation Runner with Category-Level Metrics

Runs against the live backend (server must be running on localhost:8000).
For each IN_SCOPE test case in eval_dataset.json:
  1. Query the chat endpoint
  2. Extract guardrail3_metrics from response
  3. Aggregate unsupported claim rates per category

Reports:
  - Overall Unsupported Claim Rate
  - Category-level UCR for: Severe Bleeding, CPR, Choking, Burns, Fracture
  - Per-query breakdown
  - Total supported/unsupported/invalid counts
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error
from collections import defaultdict

CHAT_ENDPOINT = "http://localhost:8000/api/v1/chat/"
EVAL_DATASET_PATH = os.path.join(os.path.dirname(__file__), "eval_dataset.json")

# Maximum items to evaluate (keep reasonable to avoid rate limits)
MAX_EVAL_ITEMS = 20

# Category groupings for UCR reporting
CATEGORY_GROUPS = {
    "Severe Bleeding": "Severe Bleeding",
    "CPR": "CPR",
    "Adult Choking": "Adult Choking",
    "Infant Choking": "Infant Choking",
    "Burns": "Burns",
    "Fracture": "Fracture",
    "Out-of-Scope": "Out-of-Scope",
    "Insufficient Evidence": "Insufficient Evidence",
}


def query_chat(question: str, timeout: int = 60) -> dict:
    """Query the chat endpoint and return the full response."""
    body = json.dumps({"message": question}).encode("utf-8")
    req = urllib.request.Request(
        CHAT_ENDPOINT,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except urllib.error.URLError as e:
        raise ConnectionError(f"Cannot reach chat endpoint: {e}")


def run_evaluation():
    print("=" * 70)
    print("LIFELINE AI — GUARDRAIL 3: UNSUPPORTED CLAIM EVALUATION")
    print("=" * 70)

    # Load eval dataset
    with open(EVAL_DATASET_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    # Filter to IN_SCOPE items only
    in_scope = [d for d in dataset if d.get("scope") == "IN_SCOPE"]

    # Sample up to MAX_EVAL_ITEMS
    eval_items = in_scope[:MAX_EVAL_ITEMS]
    print(f"Evaluating {len(eval_items)} IN_SCOPE items (max={MAX_EVAL_ITEMS})...")
    print(f"Backend: {CHAT_ENDPOINT}")
    print()

    # Aggregated metrics
    overall = {
        "total_queries": 0,
        "total_claims": 0,
        "supported": 0,
        "unsupported": 0,
        "invalid_refs": 0,
        "missing_links": 0,
        "insufficient": 0,
        "safe_fallbacks": 0,
        "regenerations": 0,
    }

    # Per-category metrics
    category_metrics = defaultdict(lambda: {
        "queries": 0,
        "total_claims": 0,
        "supported": 0,
        "unsupported": 0,
        "invalid_refs": 0,
        "insufficient": 0,
    })

    errors = []

    for i, item in enumerate(eval_items):
        item_id = item.get("id", f"item_{i}")
        category = item.get("category", "Unknown")
        question = item.get("question", "")

        print(f"[{i+1:02d}/{len(eval_items)}] {item_id} | {category} | {question[:55]}...")

        try:
            result = query_chat(question)
        except Exception as e:
            print(f"  ERROR: {e}")
            errors.append({"id": item_id, "error": str(e)})
            time.sleep(2)
            continue

        g3 = result.get("guardrail3_metrics", {})

        if not g3:
            print("  WARN: No guardrail3_metrics in response")
            time.sleep(2)
            continue

        total_q = g3.get("total_claims", 0)
        supported_q = g3.get("supported_claims", 0)
        unsupported_q = g3.get("unsupported_claims", 0)
        invalid_q = g3.get("invalid_evidence_references", 0)
        missing_q = g3.get("missing_evidence_links", 0)
        insufficient_q = g3.get("insufficient_evidence_claims", 0)
        decision = g3.get("final_decision", "UNKNOWN")
        regen = g3.get("regeneration_attempts", 0)
        ucr = g3.get("unsupported_claim_rate")

        print(
            f"  claims={total_q} supported={supported_q} "
            f"unsupported={unsupported_q} invalid={invalid_q} "
            f"decision={decision} regen={regen} "
            f"UCR={f'{ucr*100:.1f}%' if ucr is not None else 'N/A'}"
        )

        # Aggregate overall
        overall["total_queries"] += 1
        overall["total_claims"] += total_q
        overall["supported"] += supported_q
        overall["unsupported"] += unsupported_q
        overall["invalid_refs"] += invalid_q
        overall["missing_links"] += missing_q
        overall["insufficient"] += insufficient_q
        overall["regenerations"] += regen
        if decision == "SAFE_FALLBACK":
            overall["safe_fallbacks"] += 1

        # Aggregate by category
        cat_key = CATEGORY_GROUPS.get(category, category)
        category_metrics[cat_key]["queries"] += 1
        category_metrics[cat_key]["total_claims"] += total_q
        category_metrics[cat_key]["supported"] += supported_q
        category_metrics[cat_key]["unsupported"] += unsupported_q
        category_metrics[cat_key]["invalid_refs"] += invalid_q
        category_metrics[cat_key]["insufficient"] += insufficient_q

        time.sleep(2)  # Rate limit protection

    # -----------------------------------------------------------------------
    # Report
    # -----------------------------------------------------------------------
    print()
    print("=" * 70)
    print("GUARDRAIL 3 EVALUATION RESULTS")
    print("=" * 70)
    print(f"Queries evaluated:           {overall['total_queries']}")
    print(f"Total claims generated:      {overall['total_claims']}")
    print(f"Supported claims:            {overall['supported']}")
    print(f"Unsupported claims:          {overall['unsupported']}")
    print(f"Invalid evidence references: {overall['invalid_refs']}")
    print(f"Missing evidence links:      {overall['missing_links']}")
    print(f"Insufficient evidence:       {overall['insufficient']}")
    print(f"Regeneration attempts:       {overall['regenerations']}")
    print(f"Safe fallbacks triggered:    {overall['safe_fallbacks']}")

    total_c = overall["total_claims"]
    not_supported = (
        overall["unsupported"] +
        overall["invalid_refs"] +
        overall["insufficient"]
    )

    if total_c > 0:
        ucr_overall = not_supported / total_c
        print(f"\nOVERALL UNSUPPORTED CLAIM RATE = {ucr_overall*100:.1f}%")
        print(f"  ({not_supported} not-supported / {total_c} total claims)")
    else:
        print("\nOVERALL UNSUPPORTED CLAIM RATE = Not applicable — no claims generated")

    # Category-level
    print()
    print("-" * 70)
    print("CATEGORY-LEVEL UNSUPPORTED CLAIM RATE")
    print("-" * 70)
    print(f"{'Category':<30} {'Queries':>7} {'Claims':>7} {'Supported':>10} {'UCR':>8}")
    print("-" * 70)

    for cat, metrics in sorted(category_metrics.items()):
        cat_total = metrics["total_claims"]
        cat_not_supported = (
            metrics["unsupported"] +
            metrics["invalid_refs"] +
            metrics["insufficient"]
        )
        cat_ucr = (cat_not_supported / cat_total * 100) if cat_total > 0 else None
        ucr_str = f"{cat_ucr:.1f}%" if cat_ucr is not None else "N/A"
        print(
            f"{cat:<30} {metrics['queries']:>7} {cat_total:>7} "
            f"{metrics['supported']:>10} {ucr_str:>8}"
        )

    print("-" * 70)

    if errors:
        print(f"\nErrors ({len(errors)}):")
        for err in errors:
            print(f"  {err['id']}: {err['error']}")

    print("=" * 70)

    return overall, category_metrics


if __name__ == "__main__":
    run_evaluation()
