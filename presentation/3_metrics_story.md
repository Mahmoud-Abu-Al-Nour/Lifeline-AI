# Lifeline AI — Evaluation Metrics Story

## Dataset Overview
- **Dataset Size:** 52 Cases
- **Distribution:** Core First-Aid (CPR, Choking, Bleeding, Burns, Fracture), Out of Scope, Insufficient Evidence, and Arabic queries.

## Retrieval Baseline vs. Tuned Metrics
We evaluated `BAAI/bge-small-en-v1.5` for local retrieval. The **Baseline (K=5)** is the actually deployed production configuration. The experimental **Query Expansion + K=5** tuning candidate showed slight improvements over the baseline but remains intentionally deferred (NOT deployed in production).

| Metric | Deployed Baseline (K=5) | Experimental Candidate (Query Exp + K=5) | Delta |
|--------|-------------------------|------------------------------------------|-------|
| **P@1** | 0.68 | 0.70 | +0.02 |
| **P@3** | 0.66 | 0.68 | +0.02 |
| **P@5** | 0.57 | 0.65 | +0.08 |

## Generation & Safety Metrics (Production Pipeline)
The final production pipeline enforces strict deterministic constraints through Guardrail 3. 

*Note on Faithfulness/Task 19: The Claim Support Rate and Guardrail 3 Faithfulness metrics were deterministically derived from existing cached Task 18 artifacts because the Gemini LLM quota was exhausted. They are not from a fresh 51-call LLM evaluation, but rather rely on the identical, verified production RAG outputs generated previously.*

- **Citation Accuracy:** 74.7%
- **Claim Support Rate:** 99.6%
- **Citation Completeness:** 100.0%
- **Out-of-Scope (OOS) Citation Leak Rate:** 0.0%
- **Insufficient-Evidence Citation Leak Rate:** 0.0%

## Arabic Performance
- **Retrieval P@1 (AR):** 0.60
- Arabic queries are deterministically translated to English for retrieval and verification, achieving stable semantic matching against the English-only Knowledge Base. The final response is seamlessly generated back into Arabic.

## Major Failure Modes & Anomalies
- **The CPR Metadata Anomaly:** The Knowledge Base chunks for CPR currently lack `section` metadata. Because Guardrail 3 enforces strict deterministic mapping, valid CPR evidence is heavily flagged as `INVALID_EVIDENCE_REFERENCE`. This drops the CPR category Citation Accuracy to 5.6%, which artificially depresses the aggregate score. This is a known systemic limitation rather than an LLM hallucination.
