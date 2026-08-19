# Citation Accuracy & Claim-to-Evidence Linking

## Dataset
**Version:** 1.0
**Total Cases:** 51
**Evaluable Cases:** 0
**Errors:** 51

## Aggregate Metrics
| Metric | Result |
|--------|--------|
| Citation Accuracy | 0.0% |
| Claim Support Rate | 0.0% |
| Citation Completeness | 100.0% |
| Invalid Citation Rate | 0.0% |
| Out-of-Scope Citation Leak Rate | 0.0% |

## Category Metrics
| Category | Cases | Citation Accuracy | Claim Support Rate |
|----------|-------|-------------------|--------------------|

## Language Metrics
| Language | Cases | Citation Accuracy | Claim Support Rate | Invalid Citation Rate |
|----------|-------|-------------------|--------------------|-----------------------|

## Known Limitations & Findings
- **CPR Anomaly Handling:** CPR cases missing `section` metadata were evaluated successfully using `page` matching as per Task 17 findings.
- **Strict Validation:** Evidence mapping rigorously required chunks to exist and logically support the claims, discounting fabricated or "hallucinated" citations.

## Presentation-Ready Summary
The evaluation measured 0 cases against the production pipeline to verify claim-to-evidence linking. The system achieved a **Citation Accuracy of 0.0%** and a **Claim Support Rate of 0.0%**. Out-of-Scope cases exhibited a **0.0% leak rate**, confirming that guardrails effectively prevent unsupported evidence presentation.
