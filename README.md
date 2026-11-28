# Lifeline AI
### Bilingual AI-Powered First-Aid Decision Support System

Lifeline AI is a bilingual (Arabic and English) first-aid decision-support prototype designed to provide evidence-grounded guidance for emergency situations.

The system uses Retrieval-Augmented Generation (RAG) to retrieve relevant information from the **IFRC International First Aid & Resuscitation Guidelines** before generating a response. A multi-layer safety pipeline evaluates incoming queries, classifies risk, checks the system's scope, and validates generated claims against retrieved evidence.

The application combines a FastAPI backend with an Angular frontend and includes emergency triage, trusted first-aid videos, voice interaction, and nearby hospital discovery.

> **Medical Disclaimer**
>
> Lifeline AI is an educational and decision-support prototype. It is not a substitute for professional medical advice or emergency medical services, and it has not been clinically validated or approved as a medical device. In a life-threatening emergency, contact emergency services immediately.
>
> Emergency numbers configured for Egypt: Ambulance **123**, Police **122**, Fire **180**, General Emergency **112**.

---

## Project Overview

The project focuses on three main challenges:

- **Reliable information retrieval:** Providing answers grounded in recognized first-aid guidelines rather than relying solely on an LLM's internal knowledge.
- **Safety and response validation:** Applying deterministic rules and evidence-based claim validation before returning generated guidance.
- **Accessibility:** Supporting Arabic and English queries, voice interaction, and access to nearby hospitals.

### Supported Emergency Areas

The knowledge base and application are designed around first-aid topics including:

- Cardiopulmonary resuscitation (CPR)
- Adult choking
- Infant choking
- Severe bleeding
- Burns and scalds
- Suspected fractures

---

## Key Features

| Area | Implementation |
|---|---|
| Knowledge retrieval | Hybrid RAG using dense and BM25 retrieval |
| Language support | Arabic and English |
| Risk assessment | Rule-based risk classification |
| Safety controls | Deterministic hard safety rules |
| Emergency triage | CRITICAL, URGENT, NON_URGENT |
| Retrieval ranking | CrossEncoder reranking |
| Response validation | Evidence-based claim validation |
| LLM generation | Gemini with OpenAI fallback |
| Offline fallback | Deterministic emergency response |
| Evidence references | Structured citations with source details |
| Voice interaction | Browser-based speech recognition |
| Text-to-speech | Browser Speech Synthesis API |
| Hospital discovery | OpenStreetMap Overpass API |
| Interactive map | Leaflet.js |
| Trusted media | Curated British Red Cross videos |

---

## System Architecture

The system follows a modular architecture that separates the frontend, API layer, safety controls, retrieval pipeline, and response generation.

```mermaid
flowchart TD
    A[User Query] --> B[Angular Frontend]
    B --> C[FastAPI Backend]

    C --> D[Arabic to English Translation]
    D --> E[Risk Classification]
    E --> F[Hard Safety Rules]
    F --> G[Scope Classification]
    G --> H[Emergency Triage]

    H --> I[Hybrid Retrieval]

    I --> J[Dense Retrieval - Qdrant]
    I --> K[Sparse Retrieval - BM25]

    J --> L[Hybrid Fusion]
    K --> L

    L --> M[CrossEncoder Reranking]
    M --> N[Top 5 Evidence Chunks]

    N --> O[LLM Generation]
    O --> P[Claim Validation]

    P -->|Supported| Q[Structured Response]
    P -->|Unsupported| O

    Q --> B
    B --> R[Videos and Emergency UI]
    B --> S[Hospital Discovery]
```

### Technology Stack

**Backend**
- Python 3.11+
- FastAPI
- Pydantic
- Qdrant
- Sentence Transformers

**Frontend**
- Angular 19
- TypeScript
- Leaflet.js
- DOMPurify
- Web Speech API

**AI and Retrieval**
- BAAI/bge-small-en-v1.5
- BM25 (rank-bm25)
- CrossEncoder: `cross-encoder/ms-marco-MiniLM-L-6-v2`
- Gemini 2.5 Flash Lite
- OpenAI GPT-4o-mini

**Data and Infrastructure**
- JSONL knowledge base
- Local Qdrant storage
- OpenStreetMap
- Overpass API

---

## Safety Pipeline

Safety is implemented through multiple layers, with deterministic checks applied before and after LLM generation.

| Layer | Component | Responsibility |
|---|---|---|
| Guardrail 1 | Risk Classifier | Classifies query risk into CRITICAL, HIGH, MODERATE, or LOW |
| Guardrail 2 | Safety Engine | Applies hard-coded safety restrictions |
| Scope Gate | Scope Classifier | Determines whether a query belongs to the supported application scope |
| Triage Engine | Triage Engine | Assigns CRITICAL, URGENT, or NON_URGENT severity |
| Guardrail 3 | Claim Validator | Checks generated claims against retrieved evidence |

### Deterministic Safety Controls

The following components use rule-based logic rather than relying exclusively on LLM instructions:

- Scope classification
- Risk classification
- Hard safety rules
- Emergency triage
- Emergency fallback responses
- Claim validation

Examples of hard safety restrictions include pediatric medication blocking and restrictions related to tourniquet use on the neck.

The LLM is also instructed not to diagnose medical conditions. However, prompt-based instructions alone are not treated as a deterministic safety mechanism.

### Claim Validation

After generation, the system checks the response claims against the retrieved evidence.

If unsupported claims are detected, the response can be regenerated under stricter constraints, with a maximum of two attempts. If validation cannot be satisfied, the system uses a safe fallback response.

---

## RAG Architecture

The retrieval pipeline combines semantic and keyword-based search to improve the relevance of retrieved first-aid information.

### Knowledge Source

The knowledge base is built from:

**IFRC International First Aid & Resuscitation Guidelines**

The source PDF is extracted into JSONL records and processed into structured chunks for retrieval.

### Knowledge Base Statistics

| Metric | Value |
|---|---:|
| Total chunks | 567 |
| Clinical chunks | 546 |
| Education chunks | 14 |
| Glossary chunks | 7 |
| Warning chunks | 204 |
| Chunks with visual asset links | 8 |
| Median tokens per chunk | 494 |
| Mean tokens per chunk | 456 |
| Maximum tokens per chunk | 650 |

### Hybrid Retrieval Configuration

| Component | Configuration |
|---|---|
| Embedding model | `BAAI/bge-small-en-v1.5` |
| Embedding dimensions | 384 |
| Vector database | Qdrant |
| Distance metric | Cosine similarity |
| Sparse retrieval | BM25Okapi |
| Dense retrieval weight | 0.70 |
| BM25 retrieval weight | 0.30 |
| Initial retrieval candidates | Top 20 |
| Reranking model | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| Final retrieved context | Top 5 chunks |

### Retrieval Process

1. The user submits a question in Arabic or English.
2. Arabic queries are translated into English before retrieval.
3. The embedding model generates a 384-dimensional query representation.
4. Dense retrieval searches the Qdrant collection.
5. BM25 retrieves keyword-relevant documents.
6. Both retrieval results are combined using weighted fusion.
7. A CrossEncoder reranks the candidates.
8. The five highest-ranked chunks are passed to the generation layer.

The Qdrant collection uses local file-based storage, so a separate Qdrant server is not required in the current configuration.

---

## LLM Architecture

The application uses a fallback chain to handle provider failures.

| Priority | Provider | Model |
|---|---|---|
| Primary | Google Gemini | `gemini-2.5-flash-lite` |
| Fallback | OpenAI | `gpt-4o-mini` |
| Final fallback | Offline deterministic service | Hardcoded safe response |

The fallback mechanism attempts the configured providers in sequence. If external LLM providers are unavailable, the offline service returns a predefined safety message directing users to emergency services.

### Arabic Query Handling

Arabic queries are translated into English before retrieval and safety processing.

The generated response is then instructed to return the answer in Arabic, while keeping claims in English for the claim-validation process.

---

## Frontend Features

The Angular application provides the user-facing interface for interacting with the system.

### Language Support
- English and Arabic interface.
- Arabic query translation before retrieval.
- Arabic speech recognition configuration (`ar-EG`).
- Arabic text-to-speech configuration (`ar-SA`).

### Voice Interaction
- Speech-to-text using the browser Web Speech API.
- Text-to-speech using Speech Synthesis.
- Individual controls to play or stop spoken responses.

Voice input is primarily supported in Google Chrome and Microsoft Edge.

### Emergency Interface
When a query is classified as critical, the interface displays an emergency panel containing:
- Emergency status and guidance.
- One-tap ambulance call option.
- Additional emergency contact numbers.
- Nearby hospital discovery.

### Trusted First-Aid Videos

The application includes a curated media catalog of seven British Red Cross YouTube videos covering relevant first-aid topics.

Videos are selected according to the detected emergency category and are not displayed for out-of-scope or insufficient-evidence responses.

### Nearby Hospital Discovery

The application uses browser geolocation and OpenStreetMap data to locate nearby hospitals.

The discovery process:
1. Requests the user's location through browser geolocation.
2. Sends latitude and longitude to the backend.
3. Queries the Overpass API for nearby hospital records.
4. Validates and sorts the returned results.
5. Displays the results on a Leaflet map.

The current implementation searches within a 20 km radius and returns up to five hospitals.

---

## API Reference

All API endpoints use the `/api/v1` prefix.

### Chat

`POST /api/v1/chat/`

Main endpoint for first-aid queries.

**Request**

```json
{
  "message": "Someone is unconscious and not breathing. What do I do?",
  "language": "EN"
}
```

| Field | Type | Required |
|---|---|---|
| message | string | Yes |
| language | string | No |

Supported language values: `EN` and `AR`.

The response contains the generated answer, evidence sources, risk and triage classifications, confidence level, and relevant media information.

### Emergency Contacts

`GET /api/v1/emergency-contacts?country=EG`

Returns the configured emergency contacts for Egypt.

### Nearby Hospitals

`GET /api/v1/hospitals/nearby?latitude=30.05&longitude=31.23`

Returns nearby hospital information using geographic coordinates.

### Health Check

`GET /api/v1/health/`

Returns the API health status.

---

## Evaluation

The project includes a dedicated evaluation directory containing test cases, validation scripts, and experiment results.

### Evaluation Dataset

| Property | Value |
|---|---|
| Dataset | `lifeline_eval_v1.json` |
| Total test cases | 52 |
| Categories | CPR, adult choking, infant choking, severe bleeding, burns, fracture, out-of-scope, insufficient evidence, adversarial |

### Retrieval Evaluation

The following results represent the reported baseline retrieval evaluation at K=5.

| Metric | Result |
|---|---:|
| Precision@1 | 0.68 |
| Precision@3 | 0.66 |
| Precision@5 | 0.57 |

**Category-level results**

| Category | P@1 | P@3 | P@5 |
|---|---:|---:|---:|
| Infant choking | 1.00 | 1.00 | 0.90 |
| Adult choking | 0.86 | 0.90 | 0.66 |
| Severe bleeding | 0.86 | 0.81 | 0.83 |
| Burns | 0.80 | 0.73 | 0.72 |
| Fracture | 0.80 | 0.80 | 0.60 |
| CPR | 0.11 | 0.07 | 0.07 |

CPR results are affected by a known metadata mismatch: CPR chunks in Qdrant have an empty `section` field, while the evaluation dataset expects a specific section label. The project evaluation notes report that direct Qdrant inspection confirmed relevant CPR text was being retrieved.

### Faithfulness and Claim Validation

| Metric | Result |
|---|---:|
| Claim Support Rate | 99.6% |
| Faithfulness Score | 99.6% |
| Unsupported Claim Rate | 0.4% |
| Guardrail 3 Trigger Rate | 2.5% |
| Regeneration / Filtering Success Rate | 100.0% |
| Out-of-Scope Claim Leak Rate | 0.0% |
| Insufficient-Evidence Claim Leak Rate | 0.0% |

### Citation Accuracy

The citation benchmark evaluates whether generated citations correctly reference retrieved evidence chunks. It does not measure overall medical accuracy or clinical safety.

| Metric | Result |
|---|---:|
| Citation Accuracy | 74.7% |
| Claim Support Rate | 99.6% |
| Out-of-Scope Citation Leak Rate | 0.0% |
| Insufficient-Evidence Citation Leak Rate | 0.0% |

The reported citation accuracy is affected by the CPR metadata issue described above. Non-CPR categories listed in the evaluation report achieved 100% citation accuracy on that benchmark.

### Running Evaluation Scripts

```bash
# Validate the evaluation dataset
python evaluation/validate_dataset.py

# Evaluate retrieval Precision@K
python evaluation/run_precision_at_k.py

# Evaluate claim support and faithfulness
python evaluation/run_faithfulness.py

# Evaluate citation accuracy
python evaluation/run_citation_accuracy.py
```

---

## Performance

The following are approximate measurements reported for CPU-based execution.

### Startup Time

The first request triggers lazy initialization of the retrieval service, including model loading and BM25 corpus initialization.

**Expected cold-start time: 30–120 seconds.**

### Warm Request Latency

| Component | Approximate Latency |
|---|---:|
| Arabic translation | 1–3 seconds |
| Rule-based classifiers | Less than 5 ms |
| BGE-small embedding | ~40 ms |
| Qdrant query | ~6 ms |
| BM25 scoring | ~3 ms |
| CrossEncoder reranking | 2–2.5 seconds |
| Gemini generation | 3–8 seconds |
| Claim validation | Less than 50 ms |

**Reported total warm P50 latency: approximately 5–12 seconds per request.**

These figures are approximate and depend on hardware, network conditions, and external API response times.

---

## Project Structure

```text
Lifeline-AI/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── app/
│   │   ├── api/
│   │   │   └── endpoints/
│   │   │       ├── chat.py
│   │   │       ├── emergency.py
│   │   │       ├── hospitals.py
│   │   │       ├── eval_endpoint.py
│   │   │       └── health.py
│   │   ├── core/
│   │   │   └── config.py
│   │   └── services/
│   │       ├── rag_service.py
│   │       ├── hybrid_retrieval.py
│   │       ├── llm_service.py
│   │       ├── scope_classifier.py
│   │       ├── triage_engine.py
│   │       ├── risk_classifier.py
│   │       ├── safety_engine.py
│   │       ├── claim_service.py
│   │       ├── unsupported_claim_handler.py
│   │       ├── media_catalog.py
│   │       ├── hospital_discovery.py
│   │       └── emergency_contacts.py
│   ├── scripts/
│   │   ├── extract_documents.py
│   │   ├── generate_chunks.py
│   │   └── ingest_knowledge.py
│   └── qdrant_data/
│
├── frontend/
│   ├── package.json
│   ├── angular.json
│   └── src/
│       └── app/
│           ├── app.routes.ts
│           └── chat/
│               ├── chat.component.ts
│               ├── chat.component.html
│               ├── chat.component.css
│               └── markdown.pipe.ts
│
├── knowledge_base/
│   ├── raw/
│   │   └── first_aid/
│   └── processed/
│       └── chunks/
│
├── evaluation/
│   ├── datasets/
│   ├── results/
│   ├── run_precision_at_k.py
│   ├── run_faithfulness.py
│   ├── run_citation_accuracy.py
│   └── validate_dataset.py
│
├── scripts/
├── tests/
├── presentation/
├── .env.example
├── .gitignore
└── acceptance_tests.py
```

---

## Installation and Setup

### Prerequisites

| Dependency | Requirement |
|---|---|
| Python | 3.11 or higher |
| Node.js | 18 or higher |
| npm | 9 or higher |
| Git | Recent version |
| Gemini API Key | Required |
| OpenAI API Key | Optional fallback |

An internet connection is required for external LLM providers, hospital discovery, YouTube embeds, and browser speech services.

### 1. Clone the Repository

```bash
git clone https://github.com/Mahmoud-Abu-Al-Nour/Lifeline-AI.git
cd Lifeline-AI
```

### 2. Set Up the Backend

```bash
python -m venv .venv
```

On Windows:

```bash
.venv\Scripts\activate
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r backend/requirements.txt
pip install sentence-transformers
```

Note: `sentence-transformers` is required by the retrieval implementation but is not currently included in the backend requirements file.

### 3. Configure Environment Variables

Copy `.env.example` to `.env` in the repository root.

Add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key
LLM_PROVIDER=gemini
LLM_MODEL=gemini-2.5-flash-lite

GROQ_API_KEY=
OPENAI_API_KEY=
```

The OpenAI key is optional and is used for the fallback provider when configured.

### 4. Build the Knowledge Base

The local Qdrant database must be initialized before using the chat endpoint.

Run the following commands from the repository root:

```bash
python backend/scripts/extract_documents.py
python backend/scripts/generate_chunks.py
python backend/scripts/ingest_knowledge.py
```

The ingestion process:
- Extracts the IFRC PDF into structured records.
- Generates the retrieval chunks.
- Downloads the BGE-small embedding model on its first run.
- Creates the local Qdrant collection.
- Generates embeddings for the knowledge base.

The database is stored locally under `backend/qdrant_data/`.

### 5. Start the Backend

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Backend address:

`http://localhost:8000`

### 6. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm start
```

Angular development server:

`http://localhost:4200`

Open the application in Chrome or Edge.

---

## Known Limitations

The current implementation has several limitations that should be considered when evaluating or deploying the system.

1. **Prototype status:** The application has not undergone clinical validation and must not be used as a replacement for professional medical services.
2. **CPR retrieval evaluation:** CPR metadata inconsistencies affect the reported Precision@K and citation benchmark results.
3. **English knowledge base:** Arabic queries are translated into English before retrieval, which may introduce vocabulary or meaning differences.
4. **External LLM dependency:** Full response generation requires an internet connection and a configured API provider. The offline fallback provides a safety message rather than complete first-aid guidance.
5. **CPU inference latency:** CrossEncoder reranking contributes significantly to response latency on CPU hardware.
6. **Browser voice support:** Speech recognition depends on browser capabilities and is primarily supported in Chrome and Edge.
7. **Geographic coverage:** Emergency contact numbers are currently configured for Egypt.
8. **Hospital data availability:** Hospital discovery depends on OpenStreetMap and the Overpass API. Demo fallback records may be returned if the service is unavailable.
9. **No persistent conversation history:** Requests are processed independently; multi-turn conversation memory is not implemented.

---

## Security Considerations

- Keep API keys in environment variables and never commit `.env`.
- Route LLM requests through the backend rather than exposing API keys in the frontend.
- Sanitize rendered Markdown using DOMPurify.
- Restrict CORS origins before any production deployment.
- Do not use real patient information with this prototype.

---

## Contributing

Contributions are welcome, particularly in areas related to retrieval quality, safety evaluation, testing, and frontend usability.

1. Fork the repository.
2. Create a feature branch.
3. Document any new configuration variables or API changes.
4. Run the relevant tests.
5. Submit a pull request with a clear description of the changes.

Changes to safety-critical components, including the scope classifier, triage engine, safety engine, and claim-validation pipeline, should receive additional review.

---

## Author

**Mahmoud Asad Abu Al-Nour**

- GitHub: [Mahmoud-Abu-Al-Nour](https://github.com/Mahmoud-Abu-Al-Nour)

---

## License

No license file is currently present in the repository. The project license has not yet been specified.

---

*Lifeline AI — Evidence-grounded first-aid guidance with safety-focused AI architecture.*
