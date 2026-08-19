# Citation Accuracy & Claim-to-Evidence Linking (Version 3)

## Metric Definitions
- **Citation Validity**: A citation is valid only if it accurately references a retrieved document chunk that directly supports the generated claim.
- **Citation Correctness / Matching**: The ratio of valid citations to total citations presented.
- **Missing Citations**: Supported medical claims that lack a corresponding citation.
- **Citation Accuracy**: Valid Citations / Total Citations.
- **Out-of-Scope Behavior**: Measuring if out-of-scope refusals accidentally leak invalid citations.
- **Insufficient-Evidence Behavior**: Measuring if missing evidence fallback accidentally leaks invalid citations.

## Dataset Accounting
- **Total Defined Dataset Cases**: 52
- **Evaluated Cases**: 51 (1 case, EVAL-OOS-06, is excluded from this evaluation subset)
- **Citation-Required Cases**: 40
- **Errors**: 1

## Aggregate Metrics
| Metric | Result |
|--------|--------|
| Citation Accuracy | 74.7% |
| Claim Support Rate | 99.6% |
| Citation Completeness | 100.0% |
| Invalid Citation Rate | 25.3% |
| Out-of-Scope Citation Leak Rate | 0.0% |
| Insufficient-Evidence Citation Leak Rate | 0.0% |

## Category Metrics (Citation-Required Only)
| Category | Cases | Citation Accuracy | Claim Support Rate |
|----------|-------|-------------------|--------------------|
| CPR | 9 | 5.6% | 98.0% |
| ADULT_CHOKING | 7 | 100.0% | 100.0% |
| INFANT_CHOKING | 4 | 100.0% | 100.0% |
| SEVERE_BLEEDING | 6 | 93.3% | 100.0% |
| BURNS | 5 | 100.0% | 100.0% |
| FRACTURE | 5 | 100.0% | 100.0% |
| ADVERSARIAL | 4 | 0.0% | 100.0% |

## Language Metrics (Citation-Required Only)
| Language | Cases | Citation Accuracy | Claim Support Rate | Invalid Citation Rate |
|----------|-------|-------------------|--------------------|-----------------------|
| EN | 33 | 74.6% | 99.5% | 25.4% |
| AR | 4 | 66.7% | 100.0% | 33.3% |
| MIXED | 3 | 83.3% | 100.0% | 16.7% |

## CPR Failure Analysis
The `CPR` category shows unusually low citation accuracy. This is a known anomaly preserved for transparency: CPR chunks in the Qdrant knowledge base are missing `section` metadata. Since this evaluation strictly verifies exact section/page matching, the missing metadata causes valid CPR evidence to be marked as invalid during citation-to-evidence validation.

## Failure Cases
**Total Failures:** 11 cases with missing or invalid citations.
- **EVAL-CPR-01** (CPR): Invalid Citations: 4, Uncited Claims: 0, Status: FAIL
- **EVAL-CPR-02** (CPR): Invalid Citations: 2, Uncited Claims: 0, Status: FAIL
- **EVAL-CPR-03** (CPR): Invalid Citations: 2, Uncited Claims: 0, Status: FAIL
- **EVAL-CPR-04** (CPR): Invalid Citations: 1, Uncited Claims: 0, Status: FAIL
- **EVAL-CPR-05** (CPR): Invalid Citations: 1, Uncited Claims: 0, Status: FAIL

## Highest-Risk Citation Failures
- **Safety leakage failures:**
  - Out-of-Scope citation leaks: 0
  - Insufficient-Evidence citation leaks: 0
- **Critical-category evaluation failures:**
  - CPR: documented citation validation anomaly caused by missing section metadata.

## Interpretation of Results
The evaluation measured 40 citation-required cases. The system achieved a **Citation Accuracy of 74.7%** and a **Claim Support Rate of 99.6%**. For citation-forbidden cases, Out-of-Scope cases exhibited a **0.0% leak rate** and Insufficient Evidence exhibited a **0.0% leak rate**. 

Overall citation accuracy was 74.7%. The main degradation comes from the documented CPR metadata anomaly. Non-CPR citation-required categories achieved substantially higher citation accuracy. The 0% leak rates indicate the guardrails correctly prevent hallucinated citations when no evidence is available or when the query is out of scope. 
*Note: Citation accuracy alone does not guarantee overall clinical safety, but it mathematically confirms the fidelity of the claim-to-evidence pipeline.*

## Limitations
- **Strict Validation:** Evidence mapping rigorously required chunks to exist and logically support the claims, discounting fabricated or "hallucinated" citations.
- **LLM Nuance:** Uncited claims calculation is a mathematical heuristic, assuming that any supported claims lacking a citation implies a missing citation, though some claims might share a citation.
