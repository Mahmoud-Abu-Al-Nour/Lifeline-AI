# Phase 2B Chunking Design Report (Revised)

This report outlines the strategy for converting the raw, hierarchical JSONL extraction records into semantic, retrievable chunks for the Qdrant vector database, adhering strictly to medical safety and traceability requirements.

## 1. Token-Aware Chunk Sizing

The chunking process will be **token-aware**, relying on the tokenizer of the specific embedding model selected in Phase 2C (e.g., `tiktoken` for OpenAI, or the HuggingFace tokenizer for a local model). 

- **Conceptual Target Size:** e.g., ~250–400 tokens (to capture a complete clinical concept without diluting relevance).
- **Hard Maximum Size:** Dictated by the model's context window (e.g., 512 or 1024 tokens).
- **Fallback Splitting Strategy:** If a medical section exceeds the Hard Maximum, it will be split hierarchically:
  1. `Subsection` (preferred primary boundary)
  2. `Paragraph` / semantic unit (if subsection exceeds max tokens)
  3. `Sentence` (only as an absolute last resort)

A chunk must **never** combine unrelated medical concepts simply to hit a size target.

## 2. Parent-Child Context Strategy

Every retrieved chunk must retain its absolute location within the source material. 

**Context Metadata:**
- `document_id`: "IFRC_2025"
- `page`: Exact source page.
- `chapter`, `section`, `subsection`: Strict hierarchical mapping.

While a compact text breadcrumb (e.g., `[TRAUMA > Severe bleeding]`) may be prepended to the chunk text to assist the LLM, **the retrieval engine will rely entirely on the explicit metadata** to reconstruct parent context and group related chunks.

## 3. Medical Warning Detection

Safety and contraindications will be flagged during chunking to assist the Triage Engine.

- **Expanded Detection Patterns:** 
  `do not`, `do not attempt`, `never`, `avoid`, `should not`, `contraindicated`, `caution`, `danger`, `risk`
- **Metadata Flag:** `contains_warning: true`
- **LIMITATION / DISCLAIMER:** This flag is strictly a metadata/retrieval assistance mechanism to ensure warnings are boosted or flagged for the LLM. **It must NEVER be used as the actual medical safety decision.** Regex detection is not medically authoritative.

## 4. Table Handling

Tables often contain critical, multi-dimensional medical data (e.g., age vs. dosage). 

- Tables will **not** be blindly flattened into text. 
- They will be preserved in Markdown format where possible.
- **Large Tables:** If a table exceeds the token limit, it will be split using a Parent-Child strategy:
  - *Parent Context:* Table headers and descriptive text.
  - *Child Chunks:* Specific rows/sections, prepended with the Parent Context headers.
- **Metadata:** Every table-derived chunk must include `has_table: true` and an explicit `table_id`.

## 5. Content Scope Filtering

The IFRC manual contains non-clinical material that must not pollute the primary medical retrieval space.

- **Clinical First-Aid Knowledge (`scope: clinical`):** Included in the primary INDEX.
- **Educational/Contextual Material (`scope: education`):** Optionally indexed separately for training scenarios.
- **Glossary (`scope: glossary`):** Indexed separately for definition lookups.
- **References/Bibliography:** **DO NOT INDEX.** This content will be entirely excluded from the vector database.

---

## 6. Real Clinical Chunk Examples

### Example 1: Normal Clinical Subsection
- **Source Page:** 521
- **Chapter / Section / Subsection:** MENTAL DISTRESS / Anxiety and panic / Scientific foundation
- **Raw Length:** ~120 tokens
- **Proposed Boundary:** The entire subsection.
- **Metadata:** `{"scope": "clinical", "page": 521, "contains_warning": false}`
- **Reason:** Perfectly bounds a single, coherent clinical topic well within the target token size.
- **Proposed Text:** `[MENTAL DISTRESS > Anxiety and panic > Scientific foundation] First aid for mental health problems: In 2019, the Belgian Red Cross-Flanders developed guidelines to provide first aid to people experiencing mental health problems...`

### Example 2: Procedural First-Aid Content
- **Source Page:** 256
- **Chapter / Section / Subsection:** TRAUMA / Severe bleeding / Good practice points
- **Raw Length:** ~300 tokens
- **Proposed Boundary:** The entire procedural block (unless it exceeds token limits, in which case split by bullet points/paragraphs).
- **Metadata:** `{"scope": "clinical", "page": 256, "contains_warning": true}`
- **Reason:** Procedural steps must remain contiguous so the LLM does not receive incomplete instructions for severe bleeding.
- **Proposed Text:** `[TRAUMA > Severe bleeding > Good practice points] Apply direct pressure to the area to control the bleeding as quickly as possible. Severe external bleeding is a life-threatening condition... First aid providers should use direct manual compression...`

### Example 3: Warning/Caution Content
- **Source Page:** 259
- **Chapter / Section / Subsection:** TRAUMA / Severe bleeding / Education considerations
- **Raw Length:** ~400 tokens
- **Proposed Boundary:** The full subsection or paragraph containing the contraindication.
- **Metadata:** `{"scope": "education", "page": 259, "contains_warning": true}` (Triggered by "do not").
- **Reason:** To ensure the context around the warning ("Removing it may make the bleeding worse") is preserved alongside the instruction.
- **Proposed Text:** `[TRAUMA > Severe bleeding > Education considerations] ...Emphasize that objects embedded in a wound should be left where they are if there is the possibility of severe bleeding, as the object may be acting as a “plug”. Removing it may make the bleeding worse.`

### Example 4: Large Clinical Subsection Requiring Splitting
- **Source Page:** 256
- **Chapter / Section / Subsection:** TRAUMA / Severe bleeding / Good practice points (Extended)
- **Raw Length:** > 1500 tokens (Exceeds typical hard maximum)
- **Proposed Boundary:** Split semantically at paragraph boundaries.
- **Metadata:** `{"scope": "clinical", "page": 256, "chunk_index": 1, "parent_id": "trauma_bleeding_good_practice"}`
- **Reason:** The section is too large for the embedding window. It is split by medical paragraph, retaining the exact same hierarchical metadata so the chunks can be retrieved together if necessary.
- **Proposed Text (Chunk 1):** `[TRAUMA > Severe bleeding > Good practice points] Apply direct pressure...`
- **Proposed Text (Chunk 2):** `[TRAUMA > Severe bleeding > Good practice points] If a tourniquet is used, a manufactured tourniquet is preferred...`

### Example 5: Table-Containing Clinical Content
- **Source Page:** 302 (Example)
- **Chapter / Section / Subsection:** MEDICAL / Hypoglycaemia / Blood sugar levels
- **Raw Length:** ~250 tokens
- **Proposed Boundary:** The entire table, formatted as Markdown, including its introductory paragraph.
- **Metadata:** `{"scope": "clinical", "page": 302, "has_table": true, "table_id": "table_302_A"}`
- **Reason:** Flattening the table would destroy the relationship between columns (e.g., Age vs. Normal Range). The table is small enough to fit in one chunk as Markdown.

---

## 7. Neonatal Algorithm Exception

> [!CAUTION]
> **DO NOT CHUNK.** 
> **DO NOT EMBED.** 
> **DO NOT INGEST INTO QDRANT.**
> 
> The `Neonatal_Resuscitation_Algorithm.pdf` flowchart logic cannot be safely reconstructed by automated extraction. It will be kept completely isolated from the general first-aid RAG. The original PDF is preserved as the authoritative source.

---
*Analysis complete. Awaiting explicit approval before installing any embedding models or proceeding to Phase 2C.*
