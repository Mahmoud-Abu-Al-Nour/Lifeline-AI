# Lifeline AI — Frozen System Scope

## Implemented
- **Multilingual RAG Architecture:** Retrieval-Augmented Generation using English core KB and cross-lingual capability for Arabic.
- **Rule-Based Triage Engine:** Deterministic pre-retrieval routing identifying CRITICAL emergencies vs NORMAL queries.
- **Scope Classifier:** Rejects queries not related to first-aid or medical assistance.
- **Triple-Guardrail Safety System:**
  - **Guardrail 1 (Pre-Retrieval):** Reject non-first-aid queries.
  - **Guardrail 2 (Context-Aware):** Graceful fallback if evidence is insufficient (Score < 0.35).
  - **Guardrail 3 (Post-Retrieval):** Unsupported claim detection and deterministic citation filtering / LLM regeneration.
- **Contextual Side-Panel UI:** 
  - Dynamic Trusted Media (Video embeds tied to category).
  - Emergency Contacts lookup based on standard defaults.
  - Nearest Hospital Discovery (Top 3) via Overpass API with Google Maps routing.
- **Strict Evidence Citation:** In-text references `[1]` strictly mapped to deterministic UUID chunks.

- **Arabic Support & RTL UI:** Arabic queries are natively supported via translation pipelines, and the frontend properly implements RTL (Right-to-Left) alignment for Arabic content.
- **Dynamic User Geolocation:** Implemented and verified using browser `navigator.geolocation` (Task 11). Note: The current live demo uses a mocked/hardcoded location intentionally as a demo limitation for privacy and deterministic presentation.
- **Production Retrieval Pipeline:** The baseline `BGE-small (K=5)` is the actually deployed production configuration.

## Deferred (Future Work)
- **Neonatal Algorithm:** Deliberately excluded from the current knowledge base due to clinical verification complexity.
- **Experimental Retrieval Tuning:** The `Query Expansion + Top-K (K=5)` candidate from Task 17 remains an experimental candidate and is intentionally deferred. It is NOT deployed in production.

## Known Limitations
- **CPR Metadata Anomaly:** The Qdrant chunks for CPR currently lack `section` metadata. Because Guardrail 3 enforces a strict structural mapping, valid CPR evidence is heavily flagged as `INVALID_EVIDENCE_REFERENCE`, artificially dropping Citation Accuracy to 5.6%.
- **Deterministic Rigidity:** The claim-to-evidence matching is highly strict and may flag semantically accurate but imperfectly referenced claims as unsupported.
- **Quota Exceeded Fallback:** The final Faithfulness Evaluation relied on cached Task 18 metrics due to Google Gemini Free Tier 500-request daily limits exhaustion.
