# TEIR Lab — Document Intelligence

[![CI](https://github.com/Nithish810000/Text-Mining-and-Semantic-Embedding-for-Automated-and-Intelligent-Information-Retrieval/actions/workflows/ci.yml/badge.svg)](https://github.com/Nithish810000/Text-Mining-and-Semantic-Embedding-for-Automated-and-Intelligent-Information-Retrieval/actions)

Classifier-aware hybrid retrieval with page citations, inspectable scoring, a Python API, and a Next.js workbench.

## Evidence

- [100-query public-document benchmark](agentic%20RAG%20assistant/evaluations/results/public_model.md): BM25, pretrained MiniLM dense search, RRF hybrid, lexical reranking, and category routing.
- [Dataset provenance and limits](agentic%20RAG%20assistant/evaluations/README.md): public CPython v3.13.0 sources, PSF license, source checksums, and **AI-authored provisional document-level judgments**.
- [Machine-readable results](agentic%20RAG%20assistant/evaluations/results/public_model.json) include per-query rankings and failure cases.
- Backend tests, frontend typecheck/lint/build, and an offline benchmark run in CI.

This is an engineering benchmark, not independent research validation. It does not measure generated-answer faithfulness or answer-level citation correctness. The pretrained dense model and lexical reranker are named separately; the default local app still uses its disclosed hashing baseline unless configured otherwise.

## Run locally

```bash
git clone https://github.com/Nithish810000/Text-Mining-and-Semantic-Embedding-for-Automated-and-Intelligent-Information-Retrieval.git
cd Text-Mining-and-Semantic-Embedding-for-Automated-and-Intelligent-Information-Retrieval
cd 'agentic RAG assistant'
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
pnpm install --frozen-lockfile
```

Start the API with `cd backend && uvicorn app.main:app --reload`; in another terminal at `agentic RAG assistant`, run `pnpm dev`. Open http://localhost:3000. The API explorer is http://localhost:8000/docs.

[Detailed architecture, configuration, and limitations](agentic%20RAG%20assistant/README.md).

## Reproduce the comparison

From `agentic RAG assistant`:

```bash
pip install -r evaluations/requirements.txt
python evaluations/benchmark_public.py --embedding model
# Lightweight offline baseline (no model download):
python evaluations/benchmark_public.py --embedding hash
```

The source snapshots are committed; rebuilding them requires network access. Model-backed evaluation resolves an immutable model revision and records it. An independent person should review judgments before any research or accuracy claim. Do not tune against the committed evaluation set.

## Contribution

Nithish K's portfolio project, developed with AI assistance. Follow code history, tests, benchmark methods, and explicit limitations when assessing the work.
