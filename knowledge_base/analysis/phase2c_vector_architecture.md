# Phase 2C-B Vector Architecture Design

This document defines the exact architecture for embedding generation, vector storage in Qdrant, metadata schemas, and retrieval logic. No vectors or embeddings will be generated until this document is approved.

## 1. Embedding Configuration

- **Model:** `BAAI/bge-small-en-v1.5`
- **Dimensions:** 384
- **Tokenizer:** Native BGE tokenizer (via `transformers` AutoTokenizer)
- **Maximum Input Length:** 512 tokens
- **Final Chunk Hard Maximum:** 480 tokens

**Rationale:** `BAAI/bge-small-en-v1.5` is chosen because it runs highly efficiently on a local CPU (crucial for hackathon constraints and deployment simplicity) while offering top-tier performance for English technical and medical text. By hard-capping our chunks at 480 tokens (derived strictly using its native tokenizer), we ensure zero truncation errors and leave a small buffer for potential metadata injection.

## 2. Qdrant Collection

- **Collection Name:** `lifeline_first_aid_knowledge`
- **Vector Size:** 384
- **Distance Metric:** Cosine (Standard and optimal for BGE embedding models)
- **Indexing Configuration:** HNSW (Hierarchical Navigable Small World) index for fast, scalable approximate nearest neighbor search. Payload indexing will be enabled on fields like `scope`, `page`, and `chapter` for rapid filtering.
- **Versioning Strategy:** Collections will be completely rebuilt during the hackathon if the source parsing changes, utilizing a single `lifeline_first_aid_knowledge` collection. If hot-swapping is required later, a version-suffixed strategy (e.g., `lifeline_first_aid_v1`) with a Qdrant alias can be introduced.

## 3. Final Payload Schema

The architecture strictly separates the **Vector Data** (the 384-dimensional float array used solely for geometric similarity search) from the **Payload Metadata** (the structured JSON data returned alongside the vector).

```json
{
  "chunk_id": "uuid4 (string)",
  "source_id": "ifrc_guidelines",
  "document_id": "IFRC_2025",
  "document_version": "2025.1",
  "page": "integer",
  "chapter": "string",
  "section": "string",
  "subsection": "string",
  "scope": "clinical | education | glossary",
  "contains_warning": "boolean",
  "has_table": "boolean",
  "table_id": "string (optional)",
  "parent_context": "string (e.g., [TRAUMA > Severe Bleeding])",
  "related_asset_ids": "array of strings (e.g., ['img_p403_1'])",
  "content_hash": "string (SHA-256 of the text payload)",
  "ingestion_version": "string (e.g., 1.0.0)"
}
```

## 4. Visual Asset Linking

Visual assets (illustrations, diagrams) are entirely separated from the vector space. 
- **NO Image Embeddings:** There is no multimodal vector database.
- **NO Image Vectors:** Images will not be fed to an embedding model.
- **Relationship Map:** 
  `Text Chunk` → `related_asset_ids` → `Visual Asset Registry (JSON)`
- **Retrieval Flow:** When a text chunk (e.g., on Fainting, Page 403) is retrieved by Qdrant based on text similarity, the backend checks the `related_asset_ids` field. If IDs are present (e.g., `img_p403_1`), the backend serves the text alongside a standard HTTP URL path to the static image stored in `knowledge_base/processed/assets/images/`.

## 5. Retrieval Filters

Qdrant will be configured to support strict pre-filtering before vector similarity is calculated. 

- **Scope:** Hard filter to `clinical` for medical questions. `education` or `glossary` are filtered in/out depending on the user's intent.
- **Source/Document:** `source_id = ifrc_guidelines`
- **Page/Chapter/Section:** Allows restricting searches to specific chapters if the Triage Engine determines a narrow domain (e.g., `chapter = TRAUMA`).
- **Neonatal Separation:** The Neonatal algorithm is **excluded** from this collection entirely. It cannot be retrieved.
- **Warning-Related Retrieval:** The `contains_warning` boolean can be used to boost or explicitly query for contraindications during safety checks.

## 6. Source Traceability

The system maintains an unbreakable, deterministic chain of evidence:
1. **User Question** is processed.
2. **Retrieved Chunk** is returned from Qdrant.
3. The chunk's **`chunk_id`** and **`page`** metadata are explicitly passed to the LLM.
4. The LLM cites the **original PDF page**.
5. Any **related visual asset** is displayed natively via the `related_asset_ids` link.
*Result: Every generated response is perfectly traceable back to the raw source material.*

## 7. Versioning / Re-ingestion

To avoid duplicate vectors during iterative hackathon development:
- A `content_hash` (SHA-256 of the raw chunk text) is stored in the payload. 
- When re-ingesting, the script checks if a chunk with the identical `chunk_id` and `content_hash` already exists in Qdrant. If it does, ingestion is skipped. 
- If the embedding model changes (e.g., from BGE to another model), the entire collection must be dropped and recreated under a new `ingestion_version` or collection alias.

## 8. Safety Constraints

- **Retrieval is NOT Authority:** Qdrant retrieval is solely a mechanism for *evidence retrieval*. It does not reason.
- **No Medical Severity Determination:** Vector similarity scores (cosine distance) must **never** be used to determine the severity or urgency of a medical situation. 
- **Engine Separation:** The Triage Engine (rules-based routing) and the Safety Engine (post-generation validation) remain entirely separate from the Qdrant retrieval layer.
- **Neonatal Exclusion:** The Neonatal resuscitation flowchart is isolated and excluded from this vector collection to prevent hallucinated logic.

## 9. Expected Collection Statistics

Based on the finalized Phase 2C-A dataset generation:
- **Total Chunks:** 825
- **Clinical Chunks:** 797
- **Education Chunks:** 19
- **Glossary Chunks:** 9
- **Warning-flagged Chunks:** 473
- **Table Chunks:** 4
- **Visual-Linked Chunks:** ~25 (based on potentially relevant medical visual assets identified in the PDF, mapped via Page/Section metadata).
