# Evaluation guide

## Public corpus
`datasets/public_python.json` contains 100 drafted questions (five per module) over 20 CPython standard-library documents from the immutable `v3.13.0` tag. `public_docs/` preserves the actual reStructuredText source, source URLs, SHA-256 hashes, and PSF license. Rebuild with `python evaluations/build_public_dataset.py`.

Questions and module-level relevance labels were AI-assisted. They are **not independently human-reviewed annotations**. This improves on the original 15 synthetic wiring fixtures by using a real public corpus, but it is still a provisional engineering comparison. Most queries have one declared relevant document; related modules may also contain relevant material. Single-domain document-level labels cannot validate cross-domain classification or evidence at a particular chunk/page.

## Methods
`benchmark_public.py` uses the project's actual chunking, BM25, reciprocal rank fusion, lexical reranker, and diversity functions. It compares BM25, dense, hybrid, hybrid+reranking, and classifier-aware hybrid+reranking on identical inputs. A pretrained `all-MiniLM-L6-v2` encoder is used with `--embedding model`; `--embedding hash` is an explicitly labelled offline baseline. No remote model code is trusted. Revision and environment are recorded.

The document ranking deduplicates retrieved chunks to source documents. Recall@5, MRR, nDCG@10, and source-hit@1 use those document judgments. Reranking is the existing local lexical heuristic, not a neural cross-encoder. This corpus mostly falls within Software Engineering, so category routing can legitimately produce identical results.

## Timing
Ranking latency excludes batched document/query encoding and API/generation overhead. Total encoding time is recorded separately. The classifier-aware timing currently reuses the hybrid/reranker timing, so it is not a separate routing-overhead measurement. Compare quality first; do not claim these values are end-to-end application latency.

## Answer quality
No generated answers are scored. `answer_faithfulness` and `citation_correctness` are null. Correctly retrieving a source does not establish that a generated claim is supported. Human evaluation of claims and their cited passages is required before reporting citation correctness or faithfulness.

## Original smoke fixtures
`run_evals.py` and `datasets/questions.json` remain the original 15 synthetic cases. Their perfect scores only check software wiring. Do not present them as real-world model accuracy.

## Next validation
Have an independent reviewer verify all question judgments, add multiple relevant chunks and unanswerable queries, test on another domain, freeze a separately held-out set, and evaluate answer claims and citation support. Do not train or tune on evaluation queries.
