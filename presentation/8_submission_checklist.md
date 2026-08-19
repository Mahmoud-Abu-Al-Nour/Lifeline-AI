# Lifeline AI — Final Submission Checklist

## 1. Core Architecture
- [x] **Backend:** FastAPI server running and routes stable.
- [x] **Frontend:** Angular UI rendering two-column layout with dynamic side-panel.
- [x] **Knowledge Base:** IFRC core emergency guidelines indexed in Qdrant.

## 2. RAG & Safety Pipeline
- [x] **RAG:** BGE-small retrieval and Gemini response generation integrated.
- [x] **Safety - Guardrail 1:** Scope classifier rejecting non-medical queries.
- [x] **Safety - Guardrail 2:** Context-aware fallback on low retrieval scores (< 0.35).
- [x] **Safety - Guardrail 3:** Unsupported claim detection and deterministic filtering.

## 3. Features
- [x] **Arabic:** Cross-lingual RAG workflow operating seamlessly with RTL UI implemented.
- [x] **Hospitals:** Overpass API integrating live clinic data with Google Maps links (`navigator.geolocation` implemented).
- [x] **Media:** Deterministic trusted video playback for critical emergency categories.

## 4. Evaluation
- [x] **Baseline Evaluation:** Retrieval Tuning evaluated on 37 cases.
- [x] **Citation Accuracy:** Validated against deterministic KB chunk UUIDs.
- [x] **Faithfulness:** Guardrail 3 evaluated on 52 cases (using cached artifact fallback).
- [x] **Reports:** All evaluation metrics stored in `evaluation/results/`.

## 5. Presentation & Demo
- [x] **Presentation:** Scope, Architecture, and Metrics slides prepared.
- [x] **Judge Q&A:** Anticipated questions documented and answered.
- [x] **Demo Script:** 5 live scenarios defined covering core features, emergency, and out-of-scope behaviors.
- [x] **Backup Demo:** (Action Required) Ensure local video recordings or screenshots of the 5 scenarios are saved locally in case of internet/API failure during live presentation.
