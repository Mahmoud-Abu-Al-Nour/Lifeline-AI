# Slide 1: Retrieval Performance
**Objective:** Evaluate local semantic search using `BAAI/bge-small-en-v1.5`.
- **Deployed Baseline (K=5):** P@1: 0.68 | P@3: 0.66
- **Experimental Tuning (Query Exp, K=5):** P@1: 0.70 | P@3: 0.68
- **Conclusion:** Local small models provide robust baseline retrieval. The experimental Query Expansion yields minor gains but is intentionally deferred and NOT deployed in production.

# Slide 2: Citation Accuracy & Faithfulness
**Objective:** Ensure every generated claim maps exactly to a retrieved IFRC source.
- **Claim Support Rate:** 99.6%
- **Citation Completeness:** 100.0%
- **Citation Accuracy:** 74.7%
- **Anomaly Highlight:** Citation accuracy is artificially lowered by the CPR category (5.6%) due to missing section metadata in the Qdrant database, which breaks the deterministic validation logic.

# Slide 3: Guardrail 3 & Safety
**Objective:** Detect and filter unsupported medical hallucination.
- **Guardrail 3 Action:** Deterministic detection of unsupported claims with 100% successful filtering/regeneration. *(Note: Metrics derived deterministically from existing cached Task 18 artifacts due to exhausted Gemini quotas).*
- **Safety Leak Rate:** 0.0% (Out-of-Scope queries do not leak medical citations).
- **Fallback:** 0.0% Insufficient-Evidence citation leakage.

# Slide 4: Arabic Capabilities
**Objective:** Support non-English queries without duplicating the Knowledge Base.
- **Workflow:** AR Query → Translate to EN → Retrieve (P@1: 0.60) → Generate EN Claims → Output AR Response.
- **Result:** Semantic matching remains stable against the English KB. The final response is delivered with proper RTL (Right-to-Left) UI alignment and culturally accessible Arabic first-aid advice.

# Slide 5: Dynamic Local Context (Hospitals & Map)
**Objective:** Provide immediate real-world utility during a crisis.
- **Feature:** Live integration with Overpass API to locate the Top 3 nearest hospitals/clinics.
- **Implementation:** `navigator.geolocation` integration was fully implemented and verified in Task 11.
- **Demo Limitation:** The live presentation uses a mocked/hardcoded location intentionally to preserve privacy and ensure deterministic routing during the demo.
- **UX:** Interactive map view presented dynamically alongside the chat, featuring one-click "Open in Google Maps" routing.

# Slide 6: Trusted Media Integrations
**Objective:** Reinforce text instructions with verified visual aids.
- **Mechanism:** Deterministic mapping of critical emergency categories (e.g., CPR, Choking) to curated, pre-verified video demonstrations.
- **Result:** Users receive immediate, actionable multimedia guidance embedded seamlessly into the contextual side-panel alongside hospital data.
