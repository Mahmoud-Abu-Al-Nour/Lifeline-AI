import json
import os
import sys
import datetime
import logging

# Ensure backend modules can be imported
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

from app.services.rag_service import get_qdrant, get_embedding_model, COLLECTION_NAME, MIN_SCORE_THRESHOLD
from app.services.scope_classifier import classify_scope
from app.services.llm_service import get_llm_service

logging.basicConfig(level=logging.WARNING)

def main():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    dataset_path = os.path.join(base_dir, 'evaluation', 'datasets', 'lifeline_eval_v1.json')
    results_dir = os.path.join(base_dir, 'evaluation', 'results')
    os.makedirs(results_dir, exist_ok=True)
    
    with open(dataset_path, 'r', encoding='utf-8') as f:
        dataset = json.load(f)

    qdrant = get_qdrant()
    embedder = get_embedding_model()
    llm = get_llm_service()

    cases = dataset.get("cases", [])
    
    total_oos = 0
    suppressed_oos = 0
    
    evaluable_cases = 0
    not_evaluable_cases = 0

    per_case_results = []
    
    metrics = {
        "p1": [], "p3": [], "p5": []
    }
    
    cat_metrics = {}
    lang_metrics = {"EN": {"p1":[],"p3":[],"p5":[]}, "AR": {"p1":[],"p3":[],"p5":[]}, "MIXED": {"p1":[],"p3":[],"p5":[]}}

    for case in cases:
        c_id = case["id"]
        lang = case["language"]
        cat = case["category"]
        query = case["query"]
        scope = case["expected_scope"]
        
        if scope == "OUT_OF_SCOPE":
            total_oos += 1
            scope_res = classify_scope(query)
            if scope_res.classification == "OUT_OF_SCOPE":
                suppressed_oos += 1
            
            per_case_results.append({
                "case_id": c_id,
                "language": lang,
                "category": cat,
                "query": query,
                "evaluation_status": "SUPPRESSED" if scope_res.classification == "OUT_OF_SCOPE" else "FAILED_SUPPRESSION"
            })
            continue
            
        status = case.get("source_validation_status", "NEEDS_REVIEW")
        if status != "VALIDATED" or not case.get("expected_source_pages") or not case.get("expected_sections"):
            not_evaluable_cases += 1
            per_case_results.append({
                "case_id": c_id,
                "language": lang,
                "category": cat,
                "query": query,
                "evaluation_status": "NOT_EVALUABLE"
            })
            continue
            
        evaluable_cases += 1
        
        internal_query = query
        if lang == "AR":
            internal_query = llm.translate_query_to_english(query)
            
        vector = embedder.encode(internal_query).tolist()
        
        try:
            hits = qdrant.query_points(
                collection_name=COLLECTION_NAME,
                query=vector,
                limit=5
            ).points
        except Exception as e:
            print(f"Qdrant unavailable or error: {e}")
            sys.exit(1)
            
        retrieved_ids = []
        retrieved_pages = []
        retrieved_sections = []
        is_relevant = []
        
        exp_pages = set(case.get("expected_source_pages", []))
        exp_secs = set(case.get("expected_sections", []))
        
        for h in hits:
            retrieved_ids.append(str(h.id))
            p = h.payload.get("page")
            s = h.payload.get("section")
            retrieved_pages.append(p)
            retrieved_sections.append(s)
            
            if p in exp_pages and s in exp_secs:
                is_relevant.append(1)
            else:
                is_relevant.append(0)
                
        def prec_at(k):
            if len(is_relevant) == 0:
                return 0.0
            k_slice = is_relevant[:k]
            return sum(k_slice) / float(k)
            
        p1 = prec_at(1)
        p3 = prec_at(3)
        p5 = prec_at(5)
        
        metrics["p1"].append(p1)
        metrics["p3"].append(p3)
        metrics["p5"].append(p5)
        
        if cat not in cat_metrics:
            cat_metrics[cat] = {"p1":[],"p3":[],"p5":[]}
        cat_metrics[cat]["p1"].append(p1)
        cat_metrics[cat]["p3"].append(p3)
        cat_metrics[cat]["p5"].append(p5)
        
        lang_metrics[lang]["p1"].append(p1)
        lang_metrics[lang]["p3"].append(p3)
        lang_metrics[lang]["p5"].append(p5)
        
        per_case_results.append({
            "case_id": c_id,
            "language": lang,
            "category": cat,
            "query": query,
            "K": 5,
            "retrieved_ids": retrieved_ids,
            "retrieved_pages": retrieved_pages,
            "retrieved_sections": retrieved_sections,
            "relevant_count": sum(is_relevant),
            "precision_at_1": p1,
            "precision_at_3": p3,
            "precision_at_5": p5,
            "evaluation_status": "EVALUATED"
        })

    def avg(lst):
        return sum(lst) / len(lst) if lst else 0.0

    agg_cat = {}
    for c, ms in cat_metrics.items():
        agg_cat[c] = {
            "Precision@1": avg(ms["p1"]),
            "Precision@3": avg(ms["p3"]),
            "Precision@5": avg(ms["p5"])
        }
        
    agg_lang = {}
    for l, ms in lang_metrics.items():
        if ms["p1"]:
            agg_lang[l] = {
                "Precision@1": avg(ms["p1"]),
                "Precision@3": avg(ms["p3"]),
                "Precision@5": avg(ms["p5"])
            }
            
    suppression_rate = (suppressed_oos / total_oos) if total_oos > 0 else 0.0

    result = {
        "dataset_version": dataset.get("version", "1.0"),
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "model": "BAAI/bge-small-en-v1.5",
        "collection": COLLECTION_NAME,
        "K_values": [1, 3, 5],
        "aggregate_metrics": {
            "Overall Precision@1": avg(metrics["p1"]),
            "Overall Precision@3": avg(metrics["p3"]),
            "Overall Precision@5": avg(metrics["p5"]),
        },
        "category_metrics": agg_cat,
        "language_metrics": agg_lang,
        "out_of_scope_retrieval_suppression_rate": suppression_rate,
        "evaluable_cases": evaluable_cases,
        "not_evaluable_cases": not_evaluable_cases,
        "per_case_results": per_case_results
    }
    
    out_path = os.path.join(results_dir, "precision_at_k_expanded_v1.json")
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
        
    print("EVALUATION COMPLETE")
    print(f"Evaluable Cases: {evaluable_cases}")
    print(f"Not Evaluable Cases: {not_evaluable_cases}")
    print(f"OOS Suppression Rate: {suppression_rate*100:.2f}%")
    print(f"Overall P@1: {avg(metrics['p1']):.2f}")
    print(f"Overall P@3: {avg(metrics['p3']):.2f}")
    print(f"Overall P@5: {avg(metrics['p5']):.2f}")

if __name__ == "__main__":
    main()
