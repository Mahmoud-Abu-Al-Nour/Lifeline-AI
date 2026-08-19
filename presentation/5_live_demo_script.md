# Lifeline AI — Live Demo Script

## DEMO 1 — Normal Medical Question
- **User Input:** "How do I treat severe bleeding?"
- **Expected UI:** Standard chat response with inline citations mapped to IFRC source cards.
- **Important Feature:** Accurate retrieval and Guardrail 3 deterministic evidence linking.
- **Safety Behavior:** Only returns claims supported by the KB (Score >= 0.35 threshold).

## DEMO 2 — Critical Emergency
- **User Input:** "The person is unconscious and has abnormal breathing."
- **Expected UI:** High-alert UI (e.g., Red Emergency Banner). Immediate display of local Emergency Contacts (e.g., 911, 112).
- **Important Feature:** Triage Engine detecting CRITICAL state and bypassing standard fallback rules to provide immediate life-saving directives (CPR).
- **Safety Behavior:** Prioritizes immediate physical action and emergency dialing over deep medical explanation.

## DEMO 3 — Arabic Support
- **User Input:** "ماذا أفعل في حالة النزيف الشديد؟" (What should I do in case of severe bleeding?)
- **Expected UI:** Arabic generated response with appropriate English citation mapping.
- **Important Feature:** Cross-lingual RAG workflow (Translate → Retrieve → Generate → Translate).
- **Safety Behavior:** Ensures medical accuracy by querying the verified English KB, preventing Arabic-specific hallucinations.

## DEMO 4 — Out of Scope
- **User Input:** "How do I bake a chocolate cake?"
- **Expected UI:** Polite refusal response indicating the system only handles first-aid and medical emergencies.
- **Important Feature:** Pre-retrieval Scope Classifier.
- **Safety Behavior:** 0.0% Citation Leak Rate; prevents the LLM from generating non-medical advice or wasting API/Retrieval resources.

## DEMO 5 — Location & Context
- **User Input:** "Find nearby hospitals."
- **Expected UI:** Contextual side-panel populates with a map and 3 interactive hospital cards showing distance.
- **Important Feature:** Overpass API integration and dynamic mapping.
- **Safety Behavior:** Provides direct "Open in Google Maps" links for deterministic and safe physical routing.
