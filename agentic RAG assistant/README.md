# Text Mining and Semantic Embedding for Automated Document Classification and Intelligent Information Retrieval

**TEIR Lab — a classifier-aware hybrid retrieval research project.**

TEIR Lab turns heterogeneous documents into a categorized, searchable evidence corpus. It deliberately connects automated classification to retrieval instead of presenting classification as an isolated model demo.

The interface follows the project-specific visual contract in [`design.md`](design.md), adapted from the Taste Standard for an academic document-intelligence workbench.

## What the system does

```mermaid
flowchart LR
  Files["PDF / DOCX / PPTX / TXT / MD / HTML"] --> Parse["Page-aware parsing"]
  Parse --> Mine["Text mining + metadata"]
  Mine --> Classify["Document classification"]
  Classify --> Chunk["Heading-aware parent/child chunks"]
  Chunk --> Index["Dense vectors + sparse terms"]
  Query["User question"] --> Route["Query classification"]
  Route --> Filter["Confidence-gated category filter"]
  Filter --> Dense["Dense top 30"]
  Filter --> BM25["BM25 top 30"]
  Dense --> RRF["Reciprocal Rank Fusion"]
  BM25 --> RRF
  RRF --> Rerank["Rerank + diversify"]
  Rerank --> Answer["Grounded answer + page citations"]
```

Implemented now:

- text normalization that preserves natural sentences and section boundaries;
- language detection, keyword extraction, document statistics, and duplicate ratio;
- automatic document and query classification across 15 categories;
- confidence-gated routing: uncertain queries automatically fall back to global search;
- PDF page preservation and heading-aware parent/child chunking;
- contextual chunk text containing document, section, and page metadata;
- persisted dense vectors plus a real BM25 implementation;
- dense/sparse candidate retrieval, RRF fusion, relevance reranking, and near-duplicate removal;
- grounded generation with inspectable page, section, category, dense, BM25, and reranker scores;
- an honest analytics screen that never invents Recall, MRR, nDCG, or faithfulness scores;
- SQLite for the zero-setup runtime and a pgvector/RLS production schema in `supabase/`.

## Runtime profiles

The default profile is intentionally small enough to run offline:

| Stage | Zero-setup default | Production experiment |
| --- | --- | --- |
| Rich parsing | `pypdf`; text/Markdown/HTML native | Docling for DOCX/PPTX and richer layout |
| Classification | category prototype baseline | Qwen3 document embeddings + trained LinearSVC |
| Dense encoding | stable 384d hashing baseline | `Qwen/Qwen3-Embedding-0.6B` |
| Sparse retrieval | local BM25 | Qdrant sparse vectors or Postgres FTS |
| Fusion | RRF | RRF |
| Reranking | explainable local relevance reranker | `Qwen/Qwen3-Reranker-0.6B` |
| Generation | deterministic grounded synthesis | configured API LLM |

This distinction is visible in the UI. The local hashing model is never labeled as a semantic Qwen model, and quality metrics remain blank until measured.

## Quick start

### Web interface

```bash
pnpm install
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000).

### API

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open [http://localhost:8000/docs](http://localhost:8000/docs) for the API explorer.

For Docling and Qwen embeddings:

```bash
pip install -r requirements-ml.txt
export EMBEDDING_BACKEND=sentence-transformers
export EMBEDDING_MODEL=Qwen/Qwen3-Embedding-0.6B
```

The model is downloaded on first use and requires substantially more memory than the local baseline.

## Main endpoints

| Method | Route | Purpose |
| --- | --- | --- |
| `POST` | `/api/documents` | Parse, mine, classify, chunk, embed, and index a file |
| `GET` | `/api/documents` | List documents with category, confidence, language, keywords, and chunk count |
| `POST` | `/api/chat` | Run classifier-aware hybrid retrieval and return a grounded answer |
| `GET` | `/api/analytics` | Return measured corpus/index statistics |
| `GET` | `/health` | Runtime health check |

Example query:

```bash
curl http://localhost:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Explain isolation levels in database transactions","user_id":"demo-user"}'
```

The response includes `route`, `retrieval`, `citations`, per-stage trace events, and verification results.

## Evaluation

Run the backend suite:

```bash
cd backend
pytest -q
```

The tests cover cleaning, heading/page preservation, classification routing, category filtering, dense/BM25 fusion, and cited results.

For a defensible research report, add a manually verified dataset containing:

```text
query | relevant_document | relevant_chunk | graded_relevance | reference_answer
```

Then compare BM25, dense-only, hybrid, hybrid+rereanking, and classifier-aware hybrid+rereanking using Macro-F1, Recall@K, MRR, nDCG, citation correctness, and faithfulness. The Analytics screen intentionally displays `—` for these values until that labeled evaluation is run.

The included synthetic smoke set checks that classification and retrieval wiring remain reproducible:

```bash
backend/.venv/bin/python evaluations/run_evals.py
```

Its output is a software sanity check, not a research result. Replace the fixture corpus and judgments with independently labeled real documents before citing metrics in a paper or report.

## Project structure

```text
backend/app/
  agent/             bounded grounded-answer workflow
  db/                SQLite persistence and corpus analytics
  services/
    classification.py
    chunking.py
    embeddings.py
    ingestion.py
    retrieval.py
    text_mining.py
frontend/src/
  app/               Ask, Library, and Analytics routes
  components/        document-intelligence workspace
evaluations/          reproducible evaluation fixtures
supabase/             pgvector and RLS production schema
```

## Important limitations

- Scanned PDFs require an OCR-capable Docling configuration; plain `pypdf` cannot recover text from image-only pages.
- The default classifier is a conservative zero-shot baseline. Train TF-IDF+LinearSVC and Qwen3-embedding+LinearSVC models on a balanced labeled corpus before reporting classification performance.
- The local reranker is explainable and deterministic, not the Qwen3 neural reranker. The configured Qwen model name is shown as the experiment target.
- SQLite is suitable for the included local demo. Large corpora should move vector and sparse search to Qdrant or the provided pgvector production path.
- No evaluation score in the UI is synthetic.
