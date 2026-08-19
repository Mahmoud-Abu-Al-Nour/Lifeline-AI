# Expanded Baseline: Retrieval Precision@K

**Dataset Version:** 1.0  
**Baseline Status:** EXPANDED BASELINE  
**Evaluable Sample Size:** 37  
**Non-Evaluable Sample Size:** 6  

## Aggregate Metrics
- **Overall Precision@1:** 0.68
- **Overall Precision@3:** 0.66
- **Overall Precision@5:** 0.57

## Out-of-Scope Classification & Retrieval Suppression
- **Retrieval Suppression Rate for OOS cases:** 37.50% (3/8 cases suppressed)
- **Scope Classification Failure:** 62.50% of targeted OOS queries failed the regex classifier and erroneously entered the RAG pipeline.

## Category Metrics
- **ADULT_CHOKING:** P@1: 0.86, P@3: 0.90, P@5: 0.66
- **INFANT_CHOKING:** P@1: 1.00, P@3: 1.00, P@5: 0.90
- **SEVERE_BLEEDING:** P@1: 0.86, P@3: 0.81, P@5: 0.83
- **BURNS:** P@1: 0.80, P@3: 0.73, P@5: 0.72
- **FRACTURE:** P@1: 0.80, P@3: 0.80, P@5: 0.60
- **CPR:** P@1: 0.11, P@3: 0.07, P@5: 0.07

## Language Metrics
- **EN:** P@1: 0.69, P@3: 0.69, P@5: 0.59
- **AR:** P@1: 0.60, P@3: 0.47, P@5: 0.44
- **MIXED:** P@1: 0.67, P@3: 0.67, P@5: 0.60

## Known Failure Modes (For Future Tuning)
1. **CPR Retrieval is extremely poor:** The current chunking architecture groups all CPR under `Unresponsive and abnormal breathing (baby and child)`, leading to very poor semantic mapping for standard adult CPR queries (P@1: 0.11).
2. **Out-of-Scope Leakage is very high:** Only 37.5% of out-of-scope cases were caught by the `ScopeClassifier`. This forces the system to rely on `Guardrail 2` or `Guardrail 3` to reject the query, rather than cleanly dropping it at Step 0.
3. **Retrieval decays at K=5:** Across all categories, precision falls significantly by chunk #5, indicating a potential need to reduce `Top-K` to 3, or implement reranking.
4. **Arabic Semantic Drift:** The LLM translation pipeline correctly captures intent but loses some precision (P@1 drops from 0.69 to 0.60), reflecting minor vocabulary discrepancies compared to English BGE embeddings.
