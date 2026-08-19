# Lifeline AI — Final Response Structure

To guarantee a safe and deterministic user experience, the system enforces a strict hierarchical layout for every generated response. The layout prioritizes life-saving actions above educational information.

1. **Emergency Status (Banner)**
   - Displayed *only* if the Triage Engine flags the query as `CRITICAL`.
   - Highly visible red alert banner demanding immediate attention.

2. **Core Answer**
   - The direct, generated medical response from the LLM.
   - Kept concise and highly focused on the immediate user query.

3. **Actions / Step-by-Step**
   - Bulleted or numbered list of immediate first-aid instructions.
   - Contains inline citations (e.g., `[1]`) strictly mapped to the Knowledge Base.

4. **Confidence Level**
   - A visual indicator (High/Medium/Low) derived from the Retrieval Score threshold (e.g., `< 0.35` triggers Low Confidence/Fallback).

5. **Sources (Citations)**
   - Expandable source cards representing the IFRC Knowledge Base chunks actually used by the LLM (filtered by Guardrail 3).
   - Establishes absolute trust and transparency.

6. **Emergency Actions / Contacts**
   - Rendered in the contextual side-panel.
   - Displays local emergency numbers (e.g., 911, 112) for immediate dialing.

7. **Hospitals / Map**
   - Rendered in the contextual side-panel.
   - Interactive map view with the Top 3 nearest hospitals and "Open in Google Maps" routing links.

8. **Trusted Media**
   - Rendered in the contextual side-panel.
   - Relevant, pre-verified first-aid demonstration videos tied deterministically to the detected category (e.g., Choking).
