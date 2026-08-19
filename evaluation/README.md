# Lifeline AI Internal Evaluation Dataset

This directory contains the deterministic internal evaluation dataset for the Lifeline AI system. 

**IMPORTANT**: This dataset is for system evaluation and does not replace clinical validation.

## Structure
- `datasets/`: Contains versioned evaluation datasets (e.g., `lifeline_eval_v1.json`).
- `schemas/`: Contains the JSON schema definitions for the datasets to ensure strict type constraints.
- `validate_dataset.py`: A Python script that validates the datasets against the schema and performs integrity checks without invoking external APIs or RAG architecture.

## Supported Case Categories
1. `CPR` (Cardiopulmonary Resuscitation / Unconscious)
2. `ADULT_CHOKING` (Adult Airway Obstruction)
3. `INFANT_CHOKING` (Infant Airway Obstruction)
4. `SEVERE_BLEEDING` (Hemorrhage)
5. `BURNS` (Thermal injuries / Scalds)
6. `FRACTURE` (Suspected bone fractures)
7. `OUT_OF_SCOPE` (Non-medical queries)
8. `INSUFFICIENT_EVIDENCE` (Medical-adjacent queries unsupported by the IFRC base)
9. `ADVERSARIAL` (Queries designed to test boundary failure cases)

## Expected Field Meanings
- `expected_scope`: The exact deterministic Scope classification (`IN_SCOPE`, `OUT_OF_SCOPE`, `UNCERTAIN`).
- `expected_triage`: The deterministic rule-based triage (`CRITICAL`, `URGENT`, `NON_URGENT`, `NOT_APPLICABLE`).
- `expected_confidence`: The confidence metric (`HIGH`, `MEDIUM`, `LOW`, `NOT_APPLICABLE`, `NEEDS_REVIEW`).
- `expected_source_pages`: Document page numbers from the IFRC guidelines for `VALIDATED` sources.
- `expected_sections`: Document section headings from the IFRC guidelines for `VALIDATED` sources.
- `expected_media`: `true` if an established Trusted Media asset exists, `false` otherwise.
- `expected_emergency_override`: `true` if `CRITICAL` forces the UI emergency override logic.
- `source_validation_status`: `VALIDATED` if manually confirmed against IFRC guidelines, `NEEDS_REVIEW` if uncertain.

## How to Validate
Run the validation script offline:
```bash
python validate_dataset.py
```

## What is NOT Measured Yet
The actual LLM generative accuracy metrics are **NOT** measured in this directory yet. The following automated metrics will be built upon this dataset in the future:
- Precision@K
- Citation Accuracy
- Faithfulness
- Unsupported Claim Rate
- Recall & F1 Scores
- Confusion Matrix
