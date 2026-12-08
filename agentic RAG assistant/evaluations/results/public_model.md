# Public-document retrieval benchmark

100 AI-authored queries; 20 CPython v3.13.0 documents; 2904 chunks.

Encoder: `sentence-transformers/all-MiniLM-L6-v2`; revision: `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`.

| Method | Recall@5 | MRR | nDCG@10 | Source hit@1 | Ranking p95 ms |
|---|---:|---:|---:|---:|---:|
| bm25 | 0.96 | 0.8941 | 0.9167 | 0.85 | 27.899 |
| dense | 0.99 | 0.9492 | 0.9595 | 0.92 | 0.349 |
| hybrid | 1.0 | 0.9475 | 0.9609 | 0.91 | 28.26 |
| hybrid_reranked | 1.0 | 0.9392 | 0.9545 | 0.9 | 29.042 |
| classifier_hybrid_reranked | 1.0 | 0.9392 | 0.9545 | 0.9 | 29.042 |

## Limits
- AI-authored relevance judgments require independent human review.
- Single-domain, document-level relevance; not chunk-level or 15-category validation.
- No generated answers evaluated; source_hit_at_1 is not answer citation correctness.
- No test-set tuning performed. Reranker is the existing lexical heuristic, not a neural cross-encoder.

Ranking only; batched encoding and corpus indexing measured separately. Not end-to-end API latency.
Batched document/query encoding: 11.04 seconds.

## Failure examples
- How can I subtract two dates? — expected ['datetime']; retrieved ['statistics', 'collections', 'datetime'].
- How can I generate combinations of elements? — expected ['itertools']; retrieved ['collections', 'itertools', 'random'].
- How can I prefill arguments of a callable? — expected ['functools']; retrieved ['argparse', 'sqlite3', 'functools'].
- How can I round upward to an integer? — expected ['math']; retrieved ['statistics', 'unittest', 'math'].
- How do I find the greatest common divisor? — expected ['math']; retrieved ['statistics', 'math', 'collections'].
- How do I compare floats approximately? — expected ['math']; retrieved ['random', 'unittest', 'math'].
- How do I sum floats accurately? — expected ['math']; retrieved ['itertools', 'statistics', 'collections'].
- How do I derive a password key with PBKDF2? — expected ['hashlib']; retrieved ['secrets', 'hashlib', 'collections'].
- How do I raise an error for a nonzero exit code? — expected ['subprocess']; retrieved ['argparse', 'subprocess', 'csv'].
- How do I retrieve a worker exception? — expected ['concurrent.futures']; retrieved ['statistics', 'unittest', 'concurrent.futures'].
