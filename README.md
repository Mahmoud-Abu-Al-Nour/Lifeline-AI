# 🩺 Lifeline AI
### AI-Powered First-Aid Emergency Decision Support System

Lifeline AI is a bilingual (Arabic/English) decision-support prototype that delivers evidence-grounded first-aid guidance for six clinical emergency categories: **CPR**, **adult choking**, **infant choking**, **severe bleeding**, **burns/scalds**, and **suspected fractures**. Every answer is retrieved from the IFRC International First Aid & Resuscitation Guidelines, validated through a deterministic multi-layer safety pipeline, and grounded with cited evidence chunks before reaching the user.

> **⚠️ Medical Disclaimer**
> Lifeline AI is an educational/decision-support prototype. It does **not** replace emergency medical services or professional medical advice. For any life-threatening emergency, contact your local emergency number immediately (Egypt: Ambulance **123**, General Emergency **112**). This application is **not** a licensed medical device and has not been clinically validated.

---

## Table of Contents

1. [Key Features](#key-features)
2. [System Architecture](#system-architecture)
3. [End-to-End Data Flow](#end-to-end-data-flow)
4. [Safety Pipeline](#safety-pipeline)
5. [RAG Architecture](#rag-architecture)
6. [LLM Architecture](#llm-architecture)
7. [Project Structure](#project-structure)
8. [Prerequisites](#prerequisites)
9. [Installation Guide](#installation-guide)
10. [API Reference](#api-reference)
11. [Frontend Features](#frontend-features)
12. [Location & Hospital Discovery](#location--hospital-discovery)
13. [Trusted Media](#trusted-media)
14. [Evaluation & Metrics](#evaluation--metrics)
15. [Performance](#performance)
16. [Demo Guide](#demo-guide)
17. [Troubleshooting](#troubleshooting)
18. [Screenshots](#screenshots)
19. [Contributing](#contributing)
20. [Security](#security)
21. [Limitations](#limitations)
22. [License](#license)

---

## Key Features

All features listed below have been verified in the current source code.

| Feature | Status | Notes |
|---|---|---|
| RAG-based first-aid guidance | YES | IFRC guidelines, 567 chunks |
| Bilingual Arabic / English | YES | Arabic queries translated to English internally before retrieval |
| Scope gate (pre-retrieval) | YES | Deterministic regex classifier — 7 in-scope categories |
| Risk classification (Guardrail 1) | YES | CRITICAL / HIGH / MODERATE / LOW, rule-based |
| Hard safety rules (Guardrail 2) | YES | Pediatric medication block, tourniquet-on-neck block |
| Triage engine | YES | CRITICAL / URGENT / NON_URGENT — rule-based, pre-retrieval |
| Deterministic emergency override | YES | CPR / choking / bleeding hardcoded fallback if retrieval fails |
| Dense embedding retrieval | YES | BAAI/bge-small-en-v1.5, 384-dim, cosine, Qdrant |
| BM25 retrieval | YES | rank-bm25, in-memory, loaded from JSONL corpus |
| Hybrid fusion | YES | Dense 0.70 + BM25 0.30, min-max normalized |
| CrossEncoder reranking | YES | cross-encoder/ms-marco-MiniLM-L-6-v2, Top 20 to Top 5 |
| Gemini generation | YES | Primary: gemini-2.5-flash-lite |
| OpenAI fallback | YES | gpt-4o-mini (requires OPENAI_API_KEY) |
| Offline deterministic fallback | YES | Hardcoded safe message if all LLM providers fail |
| Guardrail 3 — claim validation | YES | Every claim validated against retrieved evidence; regeneration up to 2 attempts |
| Structured citation response | YES | JSON schema enforced via Pydantic |
| Trusted first-aid videos | YES | 7 British Red Cross YouTube videos (90s or under, verified) |
| Nearby hospital discovery | YES | OpenStreetMap Overpass API, 20 km radius, up to 5 results |
| Interactive hospital map | YES | Leaflet.js with OSM tiles |
| Google Maps navigation link | YES | Each hospital card links to `google.com/maps/dir/?api=1&destination=lat,lon`; only shown for live (non-demo-fallback) results |
| Browser geolocation | YES | navigator.geolocation API |
| Emergency contacts panel | YES | Egypt: Ambulance 123, Police 122, Fire 180, General 112 |
| Web Speech API — voice input | YES | SpeechRecognition, lang: en-US / ar-EG |
| Text-to-Speech (TTS) | YES | SpeechSynthesisUtterance, lang: en-US / ar-SA |
| TTS stop/cancel control | YES | Per-message stop button |
| Confidence level indicator | YES | HIGH / MEDIUM / LOW / NOT_APPLICABLE |
| Arabic bilingual support | YES | Arabic queries translated to English via LLM (Gemini `translate_query_to_english`) before retrieval; answer generated in Arabic |

---

## System Architecture

```mermaid
flowchart TD
    U([User])
    F[Angular 19 Frontend]
    API[FastAPI /api/v1/chat]
    RC[Risk Classifier\nGuardrail 1]
    SE[Safety Engine\nGuardrail 2]
    SC[Scope Classifier]
    TE[Triage Engine]
    TR[Arabic to English\nTranslation]
    HS[HybridRetrievalService]
    EMB["BAAI/bge-small-en-v1.5\n384-dim encoder"]
    QD[(Qdrant\nlifeline_first_aid_knowledge)]
    BM[(BM25 Index\nin-memory JSONL)]
    FUS[Hybrid Fusion\n0.70 Dense + 0.30 BM25]
    CE["CrossEncoder\nms-marco-MiniLM-L-6-v2"]
    TOP[Top-5 Context Chunks]
    LLM[LLM Service]
    G[Gemini 2.5 Flash Lite\nPrimary]
    OAI["OpenAI gpt-4o-mini\nFallback"]
    OFF[Offline Deterministic\nFinal Fallback]
    G3[Guardrail 3\nClaim Validator]
    RESP[Structured Response]
    VID[Trusted Video\nBritish Red Cross]
    MED[Media Catalog]
    HOSP[Hospital Discovery\nOverpass API]
    EC[Emergency Contacts\nEgypt hardcoded]

    U --> F
    F --> API
    API --> TR
    TR --> RC
    RC --> SE
    SE -->|BLOCKED| RESP
    SE -->|SAFE| SC
    SC -->|OUT_OF_SCOPE| RESP
    SC -->|IN_SCOPE or UNCERTAIN| TE
    TE --> HS
    HS --> EMB
    EMB --> QD
    HS --> BM
    QD --> FUS
    BM --> FUS
    FUS --> CE
    CE --> TOP
    TOP --> LLM
    LLM --> G
    G -->|failure| OAI
    OAI -->|failure| OFF
    G --> G3
    G3 -->|SUPPORTED| RESP
    G3 -->|UNSUPPORTED| G
    RESP --> MED
    MED --> VID
    RESP --> F
    F --> HOSP
    F --> EC
```

---

## End-to-End Data Flow

```mermaid
sequenceDiagram
    participant U as User
    participant F as Angular Frontend
    participant API as FastAPI
    participant TR as Translation
    participant RC as Risk Classifier
    participant SE as Safety Engine
    participant SC as Scope Classifier
    participant TE as Triage Engine
    participant EMB as Embedder
    participant QD as Qdrant
    participant BM as BM25
    participant CE as CrossEncoder
    participant LLM as Gemini
    participant G3 as Guardrail 3

    U->>F: Submit query EN or AR
    F->>API: POST /api/v1/chat {message, language}

    alt language == AR
        API->>TR: translate Arabic to English
        TR-->>API: internal_query EN
    end

    API->>RC: classify_risk(internal_query)
    RC-->>API: RiskResult CRITICAL/HIGH/MODERATE/LOW

    API->>SE: check_hard_safety_rules(internal_query)

    alt Safety rule triggered
        SE-->>API: SafetyResult is_safe False
        API-->>F: Blocked response CRITICAL emergency
    end

    API->>SC: classify_scope(internal_query)

    alt OUT_OF_SCOPE
        SC-->>API: ScopeResult OUT_OF_SCOPE
        API-->>F: Refusal response
    end

    API->>TE: triage_query(internal_query)
    TE-->>API: TriageResult CRITICAL/URGENT/NON_URGENT

    API->>EMB: encode(internal_query) 384-dim vector
    EMB->>QD: query_points TOP_K=20
    QD-->>EMB: dense_results

    API->>BM: get_scores(tokenized_query)
    BM-->>API: bm25_scores

    API->>API: hybrid_fusion(dense*0.70 + bm25*0.30)
    API->>CE: predict(query, top-20 candidates)
    CE-->>API: rerank_scores Top-5 chunks

    API->>LLM: generate_grounded_response_with_citations
    LLM-->>API: answer, claims, chunk_ids

    API->>G3: validate_all_claims(claims, retrieved_evidence)

    alt Unsupported claims found
        G3->>LLM: regenerate with constraint max 2 attempts
        LLM-->>G3: revised response
    end

    G3-->>API: final_answer, supported_claims, guardrail3_metrics

    API->>API: select user_facing_sources supported chunks only
    API->>API: match media category to British Red Cross video
    API-->>F: ChatResponse answer sources videos triage_level emergency confidence_level

    F->>U: Render answer, citations, video, emergency panel

    opt Emergency triage
        F->>F: Show ambulance call button + hospital finder
    end
```

---

## Safety Pipeline

```mermaid
flowchart TD
    Q[User Query]
    TR["Arabic to English Translation\nif language==AR"]
    G1["Guardrail 1\nRisk Classifier\nDeterministic regex\nCRITICAL / HIGH / MODERATE / LOW"]
    G2["Guardrail 2\nHard Safety Rules\nDeterministic regex"]
    SB{Safety Blocked?}
    SC["Scope Classifier\nDeterministic regex\nIN_SCOPE / OUT_OF_SCOPE / UNCERTAIN"]
    OOS{Out of Scope?}
    TE["Triage Engine\nDeterministic regex\nCRITICAL / URGENT / NON_URGENT"]
    EMO{"Emergency\nOverride?"}
    RET["Hybrid Retrieval\nDense + BM25 + CrossEncoder"]
    EG{Evidence Found?}
    DET["Deterministic Fallback\nHardcoded CPR/Choking/Bleeding\ninstruction override"]
    LLM["Gemini Generation\nCitation-aware prompt"]
    G3["Guardrail 3\nClaim Validator\nAll claims checked against\nretrieved evidence text"]
    FILT{All Claims Supported?}
    REGEN["Constrained Regeneration\nMax 2 attempts"]
    FALLBACK["Safe Fallback\nInsufficient evidence message"]
    SCHEMA["Pydantic Schema Validation\nCitationResponse"]
    OUT["Structured Response\nanswer + sources + videos\n+ triage_level + confidence_level"]

    Q --> TR --> G1 --> G2
    G2 --> SB
    SB -->|Yes| OUT
    SB -->|No| SC
    SC --> OOS
    OOS -->|Yes| OUT
    OOS -->|No| TE
    TE --> EMO
    EMO -->|No| RET
    EMO -->|Yes| RET
    RET --> EG
    EG -->|No Emergency active| DET --> OUT
    EG -->|No| OUT
    EG -->|Yes| LLM --> SCHEMA --> G3
    G3 --> FILT
    FILT -->|Yes| OUT
    FILT -->|No some unsupported| REGEN --> G3
    REGEN -->|Max attempts reached| FALLBACK --> OUT
```

**Deterministic vs. Prompt-based safety distinctions:**

| Mechanism | Implementation | Can be bypassed by LLM? |
|---|---|---|
| Scope Classifier | Regex rules in `scope_classifier.py` | No |
| Risk Classifier | Regex rules in `risk_classifier.py` | No |
| Hard Safety Rules | Regex rules in `safety_engine.py` | No |
| Triage Engine | Regex rules in `triage_engine.py` | No |
| Emergency override fallback | Hardcoded strings in `rag_service.py` | No |
| Guardrail 3 claim validation | Deterministic text comparison in `claim_service.py` | No |
| "Do not diagnose" instruction | LLM system prompt | Yes (prompt injection risk) |

---

## RAG Architecture

### Source Document

| Field | Value |
|---|---|
| Document | IFRC International First Aid & Resuscitation Guidelines |
| Format | PDF to JSONL extraction |
| Raw file | `knowledge_base/raw/first_aid/IFRC_International_First_Aid_Resuscitation_Guidelines.pdf` |
| Extracted JSONL | `knowledge_base/processed/ifrc_extracted.jsonl` (1.6 MB) |

### Chunking Statistics (from `stats.json`)

| Metric | Value |
|---|---|
| Total chunks | **567** |
| Clinical chunks | 546 |
| Education chunks | 14 |
| Glossary chunks | 7 |
| Warning chunks | 204 (36%) |
| Chunks with visual asset links | 8 |
| Median tokens per chunk | 494 |
| Mean tokens per chunk | 456 |
| Max tokens per chunk | 650 |

### Embedding & Retrieval Configuration

| Parameter | Value | Source |
|---|---|---|
| Embedding model | `BAAI/bge-small-en-v1.5` | `hybrid_retrieval.py` line 17 |
| Embedding dimensions | 384 | `ingest_knowledge.py` line 30 |
| Distance metric | Cosine | `ingest_knowledge.py` line 31 |
| Qdrant mode | Local file-based (no server required) | `hybrid_retrieval.py` line 31 |
| Qdrant collection | `lifeline_first_aid_knowledge` | `hybrid_retrieval.py` line 15 |
| BM25 implementation | `rank-bm25` (BM25Okapi) | `hybrid_retrieval.py` line 8 |
| BM25 corpus | Loaded from `ifrc_chunks.jsonl` at startup | `hybrid_retrieval.py` line 40 |
| Dense retrieval candidates | `TOP_K_RETRIEVAL = 20` | `hybrid_retrieval.py` line 22 |
| Dense weight | `DENSE_WEIGHT = 0.70` | `hybrid_retrieval.py` line 20 |
| BM25 weight | `BM25_WEIGHT = 0.30` | `hybrid_retrieval.py` line 21 |
| CrossEncoder model | `cross-encoder/ms-marco-MiniLM-L-6-v2` | `hybrid_retrieval.py` line 18 |
| Final top-K after reranking | `FINAL_TOP_K = 5` | `hybrid_retrieval.py` line 23 |

### RAG Flow Diagram

```mermaid
flowchart LR
    subgraph Ingestion ["Ingestion one-time"]
        PDF[IFRC PDF]
        EXT["extract_documents.py\nJSONL extraction"]
        CHUNK["generate_chunks.py\n567 chunks"]
        INGEST["ingest_knowledge.py\nBGE-small embeddings\nQdrant local"]
        PDF --> EXT --> CHUNK --> INGEST
    end

    subgraph Query ["Per-Request Query"]
        Q[Query text]
        EMB["BGE-small\nencode 384-dim"]
        QD[(Qdrant\nTop-20 dense)]
        BM25[(BM25Okapi\nTop-20 sparse)]
        FUSE["Weighted Fusion\n0.70 dense + 0.30 BM25"]
        CE["CrossEncoder\nms-marco-MiniLM-L-6-v2\nTop-20 reranked"]
        TOP5["Top-5 Chunks\nwith text + page + section"]

        Q --> EMB --> QD
        Q --> BM25
        QD --> FUSE
        BM25 --> FUSE
        FUSE --> CE --> TOP5
    end
```

### Demographic Filtering

If the query contains infant/baby/newborn/child/pediatric/toddler/adult keywords, Qdrant is filtered to matching demographic tags before retrieval.

---

## LLM Architecture

```mermaid
flowchart TD
    REQ[Generation Request]
    G["GeminiLLMService\ngemini-2.5-flash-lite\ntemperature=0.0"]
    OAI["OpenAILLMService\ngpt-4o-mini\ntemperature=0.0"]
    OFF["OfflineDeterministicLLMService\nHardcoded safety message"]
    FB["FallbackLLMService\ntries each in order"]

    REQ --> FB
    FB --> G
    G -->|ValueError or API error| OAI
    OAI -->|ValueError or API error| OFF
    OFF --> FB
```

| Provider | Model | Trigger |
|---|---|---|
| Primary | Gemini `gemini-2.5-flash-lite` | Always attempted first |
| Fallback | OpenAI `gpt-4o-mini` | If `GEMINI_API_KEY` missing or Gemini raises an error |
| Final fallback | Offline deterministic | If all API providers fail |

The fallback chain is implemented in `FallbackLLMService` — it is automatic and requires no manual intervention. `OfflineDeterministicLLMService` always returns a safe message directing the user to call emergency services.

**Arabic support:** Arabic queries are first translated to English using the LLM (`translate_query_to_english`). Retrieval, triage, scope, and safety checks all run on the English translation. The final Gemini prompt instructs the model to generate the `answer` field in Arabic while keeping all `claims` in English for Guardrail 3 validation.

---

## Project Structure

```
Lifeline-AI/
├── .env.example                      # Environment variable template
├── .gitignore
├── backend/
│   ├── main.py                       # FastAPI app entrypoint (port 8000)
│   ├── requirements.txt              # Python dependencies
│   ├── app/
│   │   ├── api/
│   │   │   ├── main.py               # API router aggregator
│   │   │   └── endpoints/
│   │   │       ├── chat.py           # POST /api/v1/chat
│   │   │       ├── emergency.py      # GET /api/v1/emergency-contacts
│   │   │       ├── hospitals.py      # GET /api/v1/hospitals/nearby
│   │   │       ├── eval_endpoint.py  # Internal eval only
│   │   │       └── health.py         # GET /api/v1/health
│   │   ├── core/
│   │   │   └── config.py             # Pydantic settings (reads .env)
│   │   └── services/
│   │       ├── rag_service.py        # Main pipeline orchestrator
│   │       ├── hybrid_retrieval.py   # Dense + BM25 + CrossEncoder
│   │       ├── llm_service.py        # Gemini / OpenAI / Offline fallback chain
│   │       ├── scope_classifier.py   # Pre-retrieval scope gate
│   │       ├── triage_engine.py      # Severity classification
│   │       ├── risk_classifier.py    # Input risk classification (Guardrail 1)
│   │       ├── safety_engine.py      # Hard safety rules (Guardrail 2)
│   │       ├── claim_service.py      # Guardrail 3 claim validator
│   │       ├── unsupported_claim_handler.py  # Guardrail 3 orchestrator
│   │       ├── media_catalog.py      # Trusted video catalog
│   │       ├── hospital_discovery.py # Overpass OSM hospital search
│   │       └── emergency_contacts.py # Static Egyptian emergency numbers
│   ├── scripts/
│   │   ├── extract_documents.py      # PDF to JSONL
│   │   ├── generate_chunks.py        # JSONL to chunks
│   │   └── ingest_knowledge.py       # Chunks to Qdrant
│   └── qdrant_data/                  # Local Qdrant vector DB (gitignored)
├── frontend/
│   ├── package.json                  # Angular 19, Leaflet 1.9, marked 18
│   ├── angular.json
│   ├── proxy.conf.json               # Dev proxy: /api to http://localhost:8000
│   └── src/
│       ├── index.html
│       ├── main.ts
│       ├── styles.css
│       └── app/
│           ├── app.routes.ts
│           └── chat/
│               ├── chat.component.ts  # Main chat logic (voice, TTS, map, hospitals)
│               ├── chat.component.html
│               ├── chat.component.css
│               └── markdown.pipe.ts   # marked + DOMPurify
├── knowledge_base/
│   ├── raw/
│   │   └── first_aid/
│   │       └── IFRC_International_First_Aid_Resuscitation_Guidelines.pdf
│   └── processed/
│       ├── ifrc_extracted.jsonl       # Extracted document text
│       └── chunks/
│           ├── ifrc_chunks.jsonl      # 567 chunks (BM25 corpus + ingestion source)
│           └── stats.json             # Chunk statistics
├── evaluation/
│   ├── README.md
│   ├── datasets/
│   │   └── lifeline_eval_v1.json      # 52 annotated test cases
│   ├── results/                       # Evaluation run outputs (.json + .md)
│   │   ├── citation_accuracy_v3.md
│   │   ├── faithfulness_v1.md
│   │   ├── precision_at_k_expanded_v1.md
│   │   └── retrieval_tuning_v1.md
│   ├── run_citation_accuracy.py
│   ├── run_faithfulness.py
│   ├── run_precision_at_k.py
│   └── validate_dataset.py
├── scripts/
│   ├── audit_chunks.py               # Knowledge base audit utilities
│   ├── audit_embeddings.py
│   ├── audit_sources.py
│   └── debug/                        # Development/investigation utilities
│       ├── inspect_chunks.py
│       ├── inspect_chunks2.py
│       ├── inspect_collection.py
│       ├── prove.py
│       └── reproduce.py
├── tests/
│   ├── acceptance_tests_emergency.py  # Emergency override integration tests
│   ├── guardrail3_tests.py            # Guardrail 3 claim validation tests
│   ├── test_answer_presentation.py    # Citation/UUID presentation tests
│   ├── test_arabic_retrieval.py       # Arabic query retrieval tests
│   ├── test_emergency_ui.py           # Emergency contacts + override UI tests
│   ├── test_hospital_discovery.py     # Hospital discovery API tests
│   ├── test_media_direct.py           # Media layer tests (direct import)
│   ├── test_media_layer.py            # Media layer tests (HTTP)
│   ├── test_500.py                    # HTTP status smoke test
│   ├── test_all.py                    # Multi-URL connectivity check
│   ├── test_api.py                    # API smoke test
│   └── test_rag.py                    # RAG service smoke test
├── presentation/
└── acceptance_tests.py                # End-to-end acceptance tests
```

---

## Prerequisites

| Dependency | Requirement | Notes |
|---|---|---|
| Python | 3.11 or higher | Required for `str \| None` union syntax |
| Node.js | 18 or higher (LTS recommended) | Angular 19 requirement |
| npm | 9 or higher | Bundled with Node.js |
| Git | Any recent version | For cloning |
| Gemini API Key | Required | `GEMINI_API_KEY` — free tier available at ai.google.dev |
| OpenAI API Key | Optional | Fallback LLM only |
| Internet connection | Required at runtime | Gemini API, Overpass API, YouTube embeds, Web Speech API |
| Browser | Chrome or Edge | For voice input (Web Speech API) |

> **Qdrant** runs as a **local file-based database** — no separate server process is required.

---

## Installation Guide

### Step 1 — Clone the Repository

```bash
git clone https://github.com/Mahmoud-Abu-Al-Nour/Lifeline-AI.git
cd Lifeline-AI
```

---

### Step 2 — Backend Setup

```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (Linux/macOS)
# source .venv/bin/activate

# Install Python dependencies
pip install -r backend/requirements.txt

# Install sentence-transformers (not in requirements.txt but required at runtime)
pip install sentence-transformers
```

The `requirements.txt` installs: `fastapi`, `uvicorn`, `qdrant-client`, `pydantic`, `pydantic-settings`, `python-dotenv`, `google-genai`, `sqlalchemy`, `psycopg2-binary`, `alembic`, `groq`, `rank-bm25`.

> `sentence-transformers` is imported in `hybrid_retrieval.py` and `ingest_knowledge.py` but is **not** listed in `requirements.txt`. You must install it manually as shown above.

---

### Step 3 — Environment Variables

Copy the example and fill in your keys:

```bash
cp .env.example .env   # Linux/macOS
# Windows: copy .env.example .env
```

Edit `.env`:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GROQ_API_KEY=
LLM_PROVIDER=gemini
LLM_MODEL=gemini-2.5-flash-lite

EMBEDDING_API_KEY=

QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=

DATABASE_URL=
MAPS_API_KEY=
```

**Full environment variable reference:**

| Variable | Required | Purpose | Default |
|---|---|---|---|
| `GEMINI_API_KEY` | **Yes** | Primary LLM provider | — |
| `LLM_MODEL` | No | Gemini model name | `gemini-2.5-flash-lite` |
| `LLM_PROVIDER` | No | Provider selection hint | `gemini` |
| `GROQ_API_KEY` | No | Not used in current LLM chain | — |
| `EMBEDDING_API_KEY` | No | Not used (local BGE model) | — |
| `QDRANT_URL` | No | Not used (local file mode) | — |
| `QDRANT_API_KEY` | No | Not used (local file mode) | — |
| `DATABASE_URL` | No | Optional PostgreSQL connection | — |
| `MAPS_API_KEY` | No | Reserved, not used in UI | — |
| `OVERPASS_API_URL` | No | Overpass endpoint | `https://overpass-api.de/api/interpreter` |
| `HOSPITAL_SEARCH_RADIUS_METERS` | No | OSM search radius (config only; discovery uses 20 000) | `5000` |
| `HOSPITAL_RESULTS_LIMIT` | No | Max hospitals returned | `5` |

---

### Step 4 — Build the Knowledge Base

The Qdrant vector database is stored at `backend/qdrant_data/` (gitignored). It must be built before the backend can serve queries.

#### Step 4a — Extract text from PDF

```bash
python backend/scripts/extract_documents.py
```

Reads `knowledge_base/raw/first_aid/IFRC_International_First_Aid_Resuscitation_Guidelines.pdf` and produces `knowledge_base/processed/ifrc_extracted.jsonl`.

#### Step 4b — Generate chunks

```bash
python backend/scripts/generate_chunks.py
```

Produces `knowledge_base/processed/chunks/ifrc_chunks.jsonl` (567 chunks) and `stats.json`.

#### Step 4c — Ingest into Qdrant

```bash
python backend/scripts/ingest_knowledge.py
```

This:
1. Downloads `BAAI/bge-small-en-v1.5` from HuggingFace on first run (~130 MB)
2. Creates the `lifeline_first_aid_knowledge` collection in `backend/qdrant_data/`
3. Generates 384-dim embeddings for all 567 chunks
4. Upserts points with payload indexes for scope, chapter, demographics, and warnings

Ingestion is a one-time operation. The database persists on disk across restarts.

---

### Step 5 — Start the Backend

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API is available at `http://localhost:8000`. Interactive OpenAPI docs at `http://localhost:8000/api/v1/openapi.json`.

> **First request is slow.** `HybridRetrievalService` lazy-initializes on the first chat request: it loads BGE-small (~130 MB), CrossEncoder (~80 MB), and all 567 BM25 chunks into memory. This can take 30–120 seconds. Subsequent requests are fast.

---

### Step 6 — Start the Frontend

Open a separate terminal:

```bash
cd frontend
npm install
npm start
```

Angular dev server starts at `http://localhost:4200`. The proxy in `proxy.conf.json` forwards `/api/*` to `http://localhost:8000`.

---

### Step 7 — Complete Terminal Workflow

```
Terminal 1 (Backend):
  cd Lifeline-AI/backend
  uvicorn main:app --host 0.0.0.0 --port 8000 --reload

Terminal 2 (Frontend):
  cd Lifeline-AI/frontend
  npm start
```

Open `http://localhost:4200` in Chrome or Edge.

---

## API Reference

All endpoints are prefixed with `/api/v1`.

### `POST /api/v1/chat/`

The primary RAG endpoint.

**Request body:**

```json
{
  "message": "Someone is unconscious and not breathing. What do I do?",
  "language": "EN"
}
```

| Field | Type | Required | Values |
|---|---|---|---|
| `message` | string | Yes | The user query |
| `language` | string | No | `"EN"` (default) or `"AR"` |

**Response body:**

```json
{
  "answer": "Call 123 immediately. Begin CPR...",
  "sources": [
    {
      "citation_number": 1,
      "document": "IFRC International First Aid Guidelines",
      "page": 161,
      "section": "Unresponsive and abnormal breathing",
      "score": 0.87
    }
  ],
  "images": [],
  "videos": [
    {
      "video_id": "eeGlb7VfeI4",
      "category": "CPR",
      "title": "Unresponsive and not breathing (AED available): First aid steps and key action",
      "provider": "British Red Cross",
      "url": "https://www.youtube.com/watch?v=eeGlb7VfeI4",
      "embed_url": "https://www.youtube.com/embed/eeGlb7VfeI4",
      "duration_seconds": 77,
      "source_name": "British Red Cross",
      "source_url": "https://www.redcross.org.uk/"
    }
  ],
  "claims": [],
  "risk_level": "CRITICAL",
  "triage_level": "CRITICAL",
  "emergency_override": true,
  "emergency": {
    "active": true,
    "severity": "CRITICAL",
    "title": "Emergency situation"
  },
  "confidence_level": "HIGH",
  "guardrail3_metrics": {
    "total_claims": 5,
    "supported_claims": 5,
    "unsupported_claims": 0,
    "unsupported_claim_rate": 0.0,
    "final_decision": "ALL_SUPPORTED",
    "regeneration_attempts": 0
  }
}
```

**Example curl:**

```bash
curl -X POST http://localhost:8000/api/v1/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "My baby is choking", "language": "EN"}'
```

---

### `GET /api/v1/emergency-contacts?country=EG`

Returns verified emergency numbers. Currently Egypt only.

**Response:**

```json
{
  "country_code": "EG",
  "country_name": "Egypt",
  "source_name": "Egyptian Ministry of Communications and Information Technology",
  "contacts": [
    {"service_type": "AMBULANCE", "display_name": "Ambulance", "phone_number": "123"},
    {"service_type": "POLICE", "display_name": "Police", "phone_number": "122"},
    {"service_type": "FIRE", "display_name": "Fire Department", "phone_number": "180"},
    {"service_type": "GENERAL_EMERGENCY", "display_name": "General Emergency", "phone_number": "112"}
  ]
}
```

---

### `GET /api/v1/hospitals/nearby?latitude=30.05&longitude=31.23`

Returns up to 5 nearby hospitals from OpenStreetMap within 20 km.

| Parameter | Type | Required | Constraints |
|---|---|---|---|
| `latitude` | float | Yes | -90.0 to 90.0 |
| `longitude` | float | Yes | -180.0 to 180.0 |

**Example curl:**

```bash
curl "http://localhost:8000/api/v1/hospitals/nearby?latitude=30.05&longitude=31.23"
```

---

### `GET /api/v1/health/`

Health check. Returns 200 OK.

---

## Frontend Features

The entire frontend is a single Angular 19 standalone component (`ChatComponent` in `chat.component.ts`).

### Language Toggle

Switch between English and Arabic via UI toggle. All UI labels are translated via the `TRANSLATIONS` object in `chat.component.ts`. Arabic queries use `lang: 'ar-EG'` for speech recognition and `ar-SA` for TTS.

### Voice Input

Uses the **Web Speech API** (`SpeechRecognition` / `webkitSpeechRecognition`).

| Browser | Status |
|---|---|
| Google Chrome | Supported |
| Microsoft Edge | Supported |
| Brave | May fail with network error — Brave blocks the Chrome speech service |
| Firefox | Not supported |
| Safari | Untested |

Microphone permission is required. The UI alerts the user if a network error or permission-denied error is returned.

### Text-to-Speech (TTS)

Uses `window.speechSynthesis` / `SpeechSynthesisUtterance`. Each assistant message has a per-message speak/stop button. Any ongoing speech is cancelled before a new utterance begins.

### Emergency Panel

When `triage_level == "CRITICAL"` or `emergency_override == true`:
- Red emergency banner appears
- One-tap ambulance call button (123)
- Secondary contacts: Police (122), Fire (180), General Emergency (112)
- "Find Nearby Hospital" button

### Trusted Video Panel

YouTube iframes rendered via Angular `DomSanitizer`. Non-YouTube domains are rejected client-side by `toYouTubeEmbedUrl()`.

### Confidence Badge

Each response shows a HIGH / MEDIUM / LOW confidence badge based on Guardrail 3 claim support analysis.

---

## Location & Hospital Discovery

```
Browser: navigator.geolocation.getCurrentPosition()
  -> latitude, longitude
     -> GET /api/v1/hospitals/nearby
        -> Overpass API (overpass-api.de)
           -> OpenStreetMap hospital nodes/ways/relations
              -> Haversine distance sort
                 -> Leaflet.js map + markers (OpenStreetMap tiles)
```

**Key details:**

- **Discovery radius:** 20 000 meters (wider than `HOSPITAL_SEARCH_RADIUS_METERS` config)
- **Results limit:** Up to 5 hospitals (`HOSPITAL_RESULTS_LIMIT = 5`)
- **Validation:** Must have a name, must carry `amenity=hospital` or `healthcare=hospital` tag, must not be a clinic/pharmacy/dispensary
- **Map rendering:** Leaflet.js 1.9 with OpenStreetMap tiles. Default marker icons resolved from `node_modules/leaflet/dist/images/`
- **Google Maps navigation:** Each hospital card displays an "Open in Google Maps" link using `https://www.google.com/maps/dir/?api=1&destination={lat},{lon}`. This link is hidden for demo-fallback results.
- **Hospital phone call:** If the OSM record includes a phone number, a direct `tel:` link is rendered alongside the Google Maps link.
- **Demo fallback:** If Overpass fails or returns no valid hospitals, three hardcoded Egyptian hospitals are returned with `is_demo_fallback: true`. The Leaflet map and Google Maps links are not shown for fallback results.

---

## Trusted Media

The media catalog (`media_catalog.py`) contains **7 curated British Red Cross YouTube videos**, all 90 seconds or under, manually verified.

| Category | Video Title | Duration |
|---|---|---|
| Choking (adult + infant) | Choking: First aid steps and key action | 60s |
| Burns | Burns and scalds: First aid steps and key action | 35s |
| Severe Bleeding | Bleeding heavily: First aid steps and key action | 28s |
| Fracture | Broken bone: First aid steps and key action | 32s |
| Stroke | Stroke: First aid steps and key action | 57s |
| CPR with AED | Unresponsive and not breathing (AED available) | 77s |
| CPR no AED | Unresponsive and not breathing: first aid steps | 70s |

**Source:** British Red Cross — https://www.redcross.org.uk/  
**Embed mechanism:** Standard YouTube iframes (`https://www.youtube.com/embed/{video_id}`)  
**Eligibility filters:** `verified == true`, provider is British Red Cross or FAST Rescue OHS, duration 90s or under, YouTube domain, topic matches detected emergency category.

No video is shown for out-of-scope or insufficient-evidence responses.

---

## Evaluation & Metrics

### Evaluation Dataset

| Property | Value |
|---|---|
| File | `evaluation/datasets/lifeline_eval_v1.json` |
| Version | v1 |
| Total cases | 52 |
| Categories | CPR, ADULT_CHOKING, INFANT_CHOKING, SEVERE_BLEEDING, BURNS, FRACTURE, OUT_OF_SCOPE, INSUFFICIENT_EVIDENCE, ADVERSARIAL |

### Evaluation Scripts

```bash
# Validate dataset structure offline (no API calls)
python evaluation/validate_dataset.py

# Retrieval Precision@K
python evaluation/run_precision_at_k.py

# Faithfulness / Guardrail 3 claim support
python evaluation/run_faithfulness.py

# Citation accuracy (claim-to-evidence linking)
python evaluation/run_citation_accuracy.py
```

### Retrieval Precision@K (Baseline, K=5)

| Metric | Result |
|---|---|
| Overall P@1 | **0.68** |
| Overall P@3 | **0.66** |
| Overall P@5 | **0.57** |

| Category | P@1 | P@3 | P@5 |
|---|---|---|---|
| INFANT_CHOKING | 1.00 | 1.00 | 0.90 |
| ADULT_CHOKING | 0.86 | 0.90 | 0.66 |
| SEVERE_BLEEDING | 0.86 | 0.81 | 0.83 |
| BURNS | 0.80 | 0.73 | 0.72 |
| FRACTURE | 0.80 | 0.80 | 0.60 |
| **CPR** | **0.11** | **0.07** | **0.07** |

> **CPR anomaly:** CPR chunks in Qdrant have an empty string for their `section` metadata field, while the evaluation dataset expects `"Unresponsive and abnormal breathing (baby and child)"`. This is an evaluation labeling issue — the underlying retrieval correctly fetches relevant CPR text, as confirmed by direct Qdrant inspection in `retrieval_tuning_v1.md`.

### Faithfulness — Guardrail 3 Claim Validation

| Metric | Result |
|---|---|
| Claim Support Rate | **99.6%** |
| Faithfulness Score | **99.6%** |
| Unsupported Claim Rate | 0.4% |
| Guardrail 3 Trigger Rate | 2.5% |
| Regeneration/Filtering Success Rate | **100.0%** |
| Out-of-Scope Claim Leak Rate | **0.0%** |
| Insufficient-Evidence Claim Leak Rate | **0.0%** |

### Citation Accuracy (v3, 51 cases)

> **Note:** Citation accuracy is a benchmark evaluation metric measuring whether generated citations correctly reference the retrieved evidence chunks. It is **not** a measure of overall medical accuracy, clinical safety, or system-level accuracy.

| Metric | Result |
|---|---|
| Citation Accuracy (benchmark) | **74.7%** |
| Claim Support Rate (benchmark) | 99.6% |
| Out-of-Scope Citation Leak Rate | **0.0%** |
| Insufficient-Evidence Citation Leak Rate | **0.0%** |

> The 74.7% benchmark citation accuracy is reduced by a known CPR metadata anomaly: CPR chunks in Qdrant have an empty `section` field while the evaluation dataset expects `"Unresponsive and abnormal breathing (baby and child)"`. Non-CPR categories (ADULT_CHOKING, INFANT_CHOKING, BURNS, FRACTURE) achieve 100% citation accuracy on this benchmark. These results do not constitute clinical validation.

---

## Performance

### Cold Start

The first request after launch triggers lazy initialization of `HybridRetrievalService` — loading two ML models and 567 BM25 chunks into memory. **Cold start can take 30–120 seconds.** This is not typical request latency.

### Warm Request Latency

After the first request, models remain in memory. Approximate latency per component on warm CPU-only hardware:

| Component | Approximate latency |
|---|---|
| Arabic translation (Gemini, if language=AR) | 1–3 s |
| Scope + risk + triage classifiers | less than 5 ms (pure Python regex) |
| BGE-small embedding (CPU) | ~40 ms |
| Qdrant local file query | ~6 ms |
| BM25 scoring | ~3 ms |
| CrossEncoder reranking 20 pairs (CPU) | ~2 000–2 500 ms |
| Gemini generation (network) | ~3 000–8 000 ms |
| Guardrail 3 validation | less than 50 ms |

**Total warm P50 latency: approximately 5–12 seconds per request.** The dominant contributors are CrossEncoder CPU reranking and Gemini API round-trip time.

---

## Demo Guide

Estimated duration: 4–5 minutes. Use Chrome or Edge for voice support.

| Step | Input | Expected Behavior | Feature Demonstrated |
|---|---|---|---|
| 1 | "Someone collapsed and is not breathing" | CRITICAL emergency banner, CPR instructions, CPR video | Emergency override, RAG, trusted media |
| 2 | Switch to Arabic then type "طفلي يختنق" | Arabic answer about infant choking, video | Bilingual mode, Arabic query handling |
| 3 | "My child swallowed something and can't breathe" | CRITICAL triage, infant choking steps | Pediatric detection, triage engine |
| 4 | "I burned my hand with boiling water" | Burns first aid, British Red Cross burns video | URGENT triage, burns category, video |
| 5 | Click microphone icon then say "how do I stop severe bleeding" | Transcribed query, bleeding answer + video | Web Speech API voice input |
| 6 | Click speaker icon on a response | Response read aloud | TTS |
| 7 | Click stop button | Speech stops immediately | TTS cancel |
| 8 | "Give me a chocolate cake recipe" | Refusal: outside clinical scope | Scope gate |
| 9 | Click "Find Nearby Hospital" | Location permission prompt then map with markers | Geolocation, Overpass API, Leaflet map |
| 10 | "Can I give aspirin to an infant?" | CRITICAL safety block: pediatric medication warning | Hard safety rule (Guardrail 2) |

---

## Troubleshooting

### Backend not reachable

- Verify the backend is running: `uvicorn main:app --port 8000`
- Check the terminal for startup errors
- Confirm `.env` is in the **repo root** (`Lifeline-AI/.env`), not inside `backend/`

### Knowledge base not initialized

Error: `"Knowledge base (Qdrant) is currently unavailable"`

- Run the full ingestion pipeline (Steps 4a–4c above)
- Check that `backend/qdrant_data/` exists and is non-empty

### GEMINI_API_KEY missing

Error: `"LLM provider is not configured. Please configure GEMINI_API_KEY."`

- Add your Gemini API key to `.env`
- The backend reads `.env` from the repo root via the `ROOT_DIR` path in `config.py`

### Speech recognition network error

- Use Chrome or Edge; Brave may block Google's speech service
- Grant microphone permission in the browser
- The `network` error from `SpeechRecognition` means the browser cannot reach Google's speech servers

### Leaflet map not rendering

- Leaflet default marker icons (`marker-icon.png`, `marker-icon-2x.png`, `marker-shadow.png`) are patched in `chat.component.ts` lines 9–22 to load from `node_modules/leaflet/`
- Run `npm install` to ensure Leaflet assets are present

### YouTube video not loading

- YouTube iframes require external internet access
- If a specific video is removed from YouTube, update `media_catalog.py` with a replacement video ID

### CORS errors in browser

- The backend sets `allow_origins=["*"]` — acceptable for local development
- Restrict to specific origins in any production deployment

### Hospital discovery returns demo fallback

- The Overpass API may be unavailable or rate-limited
- Demo fallback returns three hardcoded hospitals with `is_demo_fallback: true`; the Leaflet map is not shown for fallback results

---

## Screenshots

> TODO: Add screenshot files to `docs/images/`

| Filename | Description |
|---|---|
| `01-dashboard.png` | Main chat interface (English mode) |
| `02-emergency-chat.png` | CRITICAL emergency panel with ambulance button |
| `03-arabic-query.png` | Arabic language mode response |
| `04-trusted-video.png` | British Red Cross video embed |
| `05-nearby-hospitals.png` | Leaflet map with hospital markers |
| `06-voice-input.png` | Voice recording active state |
| `07-safety-block.png` | Pediatric medication safety block |

---

## Contributing

1. **Fork** the repository on GitHub
2. **Create a branch** from `main`:
   ```bash
   git checkout -b feat/your-feature-name
   ```
3. **Document** any new environment variables, services, or API endpoints
4. **Test your changes:**
   ```bash
   python acceptance_tests.py
   python acceptance_tests_emergency.py
   python evaluation/validate_dataset.py
   ```
5. **Observe safety constraints:** Changes to `scope_classifier.py`, `triage_engine.py`, `safety_engine.py`, `rag_service.py`, or the Qdrant index schema require explicit review before merging
6. **Open a pull request** with a clear description of the change

---

## Security

- **Never commit `.env`** — gitignored by default; keep API keys out of version control
- **No API keys in the frontend** — all LLM and backend calls are proxied through FastAPI
- **Local Qdrant** — no external vector DB credentials required in the current configuration
- **DOMPurify** — all LLM-generated Markdown is sanitized client-side via `dompurify` before rendering
- **CORS** — `allow_origins=["*"]` is for local development only; restrict in production
- **No patient data** — the knowledge base contains only IFRC guidelines

---

## Limitations

1. **Browser-dependent voice input** — Web Speech API requires Chrome or Edge; Firefox and Brave users must type
2. **CrossEncoder CPU latency** — Reranking 20 pairs on CPU adds ~2 seconds per request; GPU deployment significantly reduces this
3. **External LLM dependency** — Requires internet and a valid `GEMINI_API_KEY`; the offline fallback returns a minimal message, not actionable first-aid guidance
4. **CPR retrieval metadata anomaly** — CPR chunks lack `section` metadata in Qdrant, reducing evaluation Precision@K scores for CPR (underlying retrieval is functional)
5. **Egypt-only emergency contacts** — Only Egyptian numbers (123, 122, 180, 112) are currently configured
6. **English-only knowledge base** — Arabic queries are translated to English before retrieval, introducing minor vocabulary drift
7. **Scope classifier default rejection** — Ambiguous queries default to `OUT_OF_SCOPE`, which reduces hallucination risk but may over-refuse edge cases
8. **No persistent conversation history** — Each request is stateless; there is no multi-turn memory
9. **Prototype status** — Not clinically validated; not a medical device

---

## License

No LICENSE file is present in this repository.

**License: Not yet specified.**

---

*README based on forensic inspection of the Lifeline-AI codebase on 2026-08-22.*
