# Lifeline AI — Retrieval Evaluation Report

## Configuration
| Parameter | Value |
|-----------|-------|
| Embedding Model | `BAAI/bge-small-en-v1.5` |
| Collection | `lifeline_first_aid_knowledge` |
| Production K | `5` |
| K Values Evaluated | `[3, 5, 8, 10]` |
| Relevance Method | `section_name_AND_page_matching_no_llm` |
| IN_SCOPE Items | `53` |
| Items Evaluated | `53` |
| Avg Retrieval Time | `2059.6ms` |
| Current Strategy | `pure_cosine_similarity_top_k` |

## Overall Precision@K (IN_SCOPE items)

| K | Precision@K | % |
|---|-------------|---|
| 3 | 0.7044 | 70.4% |
| 5 | 0.6943 | 69.4% |
| 8 | 0.6344 | 63.4% |
| 10 | 0.5925 | 59.2% |

## Category-Level Results

| Category | P@3 | P@5 | P@8 | P@10 |
|----------|-----|-----|-----|------|
| Adult Choking | 0.714 | 0.686 | 0.589 | 0.543 |
| Bone Fracture | 0.767 | 0.800 | 0.700 | 0.640 |
| Burns | 0.867 | 0.840 | 0.825 | 0.830 |
| CPR / Resuscitation | 0.333 | 0.309 | 0.284 | 0.227 |
| Infant Choking | 0.933 | 0.960 | 0.800 | 0.680 |
| Severe Bleeding | 0.767 | 0.740 | 0.713 | 0.700 |

## Retrieval Strategy Comparison (K=5)

| Strategy | P@5 | % |
|----------|-----|---|
| A_baseline_top5_no_threshold | 0.6943 | 69.4% |
| B_top5_with_score_threshold_0.55 | 0.6943 | 69.4% |
| C_top5_clinical_scope_filter | 0.6943 | 69.4% |

## Failure Mode Summary

| Failure Type | Count |
|--------------|-------|
| `page_mismatch` | 3 |
| `section_miss` | 8 |
| `low_precision` | 1 |

## Notable Failures (P@5 < 0.4)

- **SB-005** [Severe Bleeding]: Should I remove an object embedded in a wound?
  - Type: `page_mismatch` — Section 'Severe bleeding' retrieved but pages {275, 276, 261, 287} not in expected {258, 259}

- **CPR-001** [CPR / Resuscitation]: Someone is unconscious and not breathing normally. What should I do?
  - Type: `section_miss` — Section 'Unresponsive and abnormal breathing' not in top-10. Retrieved: ['Drowning', '', 'Unresponsi

- **CPR-002** [CPR / Resuscitation]: How do I perform chest compressions correctly?
  - Type: `section_miss` — Section 'Unresponsive and abnormal breathing' not in top-10. Retrieved: ['', 'Unresponsive and abnor

- **CPR-003** [CPR / Resuscitation]: What is the compression-to-breath ratio for CPR?
  - Type: `section_miss` — Section 'Unresponsive and abnormal breathing' not in top-10. Retrieved: ['', 'Unresponsive and abnor

- **CPR-006** [CPR / Resuscitation]: When should I stop CPR?
  - Type: `section_miss` — Section 'Unresponsive and abnormal breathing' not in top-10. Retrieved: ['', 'Unresponsive and abnor

- **CPR-007** [CPR / Resuscitation]: What does AED stand for and how do I use it?
  - Type: `section_miss` — Section 'Unresponsive and abnormal breathing' not in top-10. Retrieved: ['available']

- **CPR-008** [CPR / Resuscitation]: The person is breathing but unconscious. Should I still do CPR?
  - Type: `low_precision` — P@5=0.20. Expected section: 'Unresponsive and breathing normally'. Retrieved: ['', 'Unresponsive and

- **CPR-010** [CPR / Resuscitation]: Someone had a cardiac arrest. What are the immediate steps?
  - Type: `section_miss` — Section 'Unresponsive and abnormal breathing' not in top-10. Retrieved: ['', 'available', 'overdose'

- **CPR-011** [CPR / Resuscitation]: How deep should chest compressions be for an adult?
  - Type: `section_miss` — Section 'Unresponsive and abnormal breathing' not in top-10. Retrieved: ['', 'Unresponsive and abnor

- **CHK-002** [Adult Choking]: How do I perform the Heimlich manoeuvre?
  - Type: `page_mismatch` — Section 'Choking' retrieved but pages {209, 188, 220, 239} not in expected {232, 233}

- **CHK-003** [Adult Choking]: A person cannot breathe and is turning blue. What do I do?
  - Type: `section_miss` — Section 'Choking' not in top-10. Retrieved: ['Drowning', '', 'Breathing difficulties']

- **BRN-005** [Burns]: Should I burst a blister from a burn?
  - Type: `page_mismatch` — Section 'Burns' retrieved but pages {288, 284, 287} not in expected {273, 274, 275}


---
> Ground truth uses **section-name and page matching** from the evaluation dataset.
> No LLM was used to evaluate retrieval relevance.
> Production parameters were NOT changed.