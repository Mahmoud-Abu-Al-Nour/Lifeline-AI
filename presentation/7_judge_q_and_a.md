# Lifeline AI — Judge Q&A Preparation

**Q: Why RAG?**
A: Medical advice requires absolute factual grounding. Generative LLMs hallucinate. RAG allows us to anchor the LLM's answers to an immutable, verifiable knowledge base, ensuring every instruction is backed by trusted evidence.

**Q: Why IFRC?**
A: The International Federation of Red Cross and Red Crescent Societies (IFRC) provides globally recognized, standardized, and medically vetted first-aid guidelines. 

**Q: Why BGE-small?**
A: `BAAI/bge-small-en-v1.5` is highly efficient, runs locally without latency, and punches above its weight class in semantic retrieval, providing an excellent P@1 baseline (0.68) for our specific dataset.

**Q: Why Qdrant?**
A: Qdrant offers a lightweight, high-performance local vector database (via SQLite in local mode) that integrates seamlessly with our backend without requiring complex cloud infrastructure for deployment.

**Q: Why not let the LLM decide severity?**
A: LLMs are probabilistic and prone to edge-case failures. Medical triage is a life-or-death decision. We use a deterministic, Rule-Based Triage Engine to classify severity instantly and reliably before the LLM is even invoked.

**Q: How is hallucination controlled?**
A: Through a Triple-Guardrail system: Pre-retrieval scope classification, post-retrieval confidence thresholds (Score < 0.35 falls back), and Guardrail 3 claim validation.

**Q: How are citations validated?**
A: Citations are validated strictly. The LLM must output explicit `[1]` markers, and we map these back to the exact Qdrant chunk UUIDs. If the chunk isn't in the retrieved context, the citation is invalid.

**Q: How does Guardrail 3 work?**
A: It parses the generated response, extracts all medical claims, and deterministically compares them against the retrieved evidence text. If unsupported claims are found, it triggers a constrained regeneration (max 2 attempts) or safely filters them out entirely.

**Q: How does Arabic work?**
A: We use a cross-lingual RAG workflow. Arabic queries are translated to English, retrieved against the English KB, and then the English evidence is provided to the LLM with a strict prompt to generate the final response in Arabic while keeping citations and verification claims in English.

**Q: Why was the Neonatal Algorithm excluded?**
A: Neonatal emergencies are highly specialized and sensitive. It was deliberately excluded to avoid presenting potentially dangerous guidance until strict clinical verification protocols can be established.

**Q: How does location work?**
A: The browser's `navigator.geolocation` API is fully implemented to get dynamic user coordinates. However, for the live demo, we intentionally use a mocked/deterministic coordinate system to ensure privacy and consistent routing while querying the Overpass API.

**Q: Where do hospital results come from?**
A: Hospital and clinic POIs are queried live from the Overpass API (OpenStreetMap data) using the `nwr[amenity=hospital]` tag, and sorted by physical distance.

**Q: How are media sources trusted?**
A: Media is not searched dynamically. We use a strictly curated, deterministic mapping table linking high-risk categories (like CPR or Choking) directly to pre-verified demonstration videos.

**Q: What are the biggest known limitations?**
A: The rigid deterministic nature of Guardrail 3 sometimes flags valid evidence if the metadata is imperfect (e.g., the known CPR anomaly where missing `section` tags cause false-negative validation).

**Q: What would you improve next?**
A: Deploying the experimental Task 17 Query Expansion to production, extending the implemented RTL Arabic support to full UI chrome translation, and expanding the Knowledge Base to include verified Pediatric/Neonatal guidelines.
