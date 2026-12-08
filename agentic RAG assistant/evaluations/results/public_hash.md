# Public-document retrieval benchmark

100 AI-authored queries; 20 CPython v3.13.0 documents; 2904 chunks.

Encoder: `Local hashing baseline (384d)`; revision: `None`.

| Method | Recall@5 | MRR | nDCG@10 | Source hit@1 | Ranking p95 ms |
|---|---:|---:|---:|---:|---:|
| bm25 | 0.96 | 0.8941 | 0.9167 | 0.85 | 29.927 |
| dense | 0.9 | 0.8029 | 0.8404 | 0.72 | 0.414 |
| hybrid | 0.96 | 0.8681 | 0.8984 | 0.79 | 30.324 |
| hybrid_reranked | 0.97 | 0.8411 | 0.8752 | 0.75 | 31.017 |
| classifier_hybrid_reranked | 0.97 | 0.8411 | 0.8752 | 0.75 | 31.017 |

## Limits
- AI-authored relevance judgments require independent human review.
- Single-domain, document-level relevance; not chunk-level or 15-category validation.
- No generated answers evaluated; source_hit_at_1 is not answer citation correctness.
- No test-set tuning performed. Reranker is the existing lexical heuristic, not a neural cross-encoder.

Ranking only; batched encoding and corpus indexing measured separately. Not end-to-end API latency.
Batched document/query encoding: 0.42 seconds.

## Failure examples
- How can I indent serialized JSON? — expected ['json']; retrieved ['sqlite3', 'json', 'subprocess'].
- How do I read CSV rows into dictionaries? — expected ['csv']; retrieved ['sqlite3', 'collections', 'csv'].
- How do I emit an application warning? — expected ['logging']; retrieved ['subprocess', 'logging', 'unittest'].
- How can I send log records to a file? — expected ['logging']; retrieved ['unittest', 'logging', 'sqlite3'].
- How do log handlers and formatters work? — expected ['logging']; retrieved ['argparse', 'logging', 'pathlib'].
- How do I include exception information in a log? — expected ['logging']; retrieved ['datetime', 'unittest', 'argparse'].
- How can I subtract two dates? — expected ['datetime']; retrieved ['collections', 'statistics', 'itertools'].
- How can I convert between timezones? — expected ['datetime']; retrieved ['sqlite3', 'datetime', 'argparse'].
- Which container efficiently appends and removes at both ends? — expected ['collections']; retrieved ['random', 'argparse', 'collections'].
- How do I count occurrences of each item? — expected ['collections']; retrieved ['itertools', 'collections', 're'].
- How can I combine several mappings into a single view? — expected ['collections']; retrieved ['re', 'collections', 'subprocess'].
- How can I generate combinations of elements? — expected ['itertools']; retrieved ['collections', 'itertools', 'statistics'].
- How can I prefill arguments of a callable? — expected ['functools']; retrieved ['sqlite3', 'argparse', 'subprocess'].
- How can I round upward to an integer? — expected ['math']; retrieved ['sqlite3', 'statistics', 'unittest'].
- How do I find the greatest common divisor? — expected ['math']; retrieved ['re', 'math', 'logging'].
- How do I compare floats approximately? — expected ['math']; retrieved ['random', 'pathlib', 'logging'].
- How do I sum floats accurately? — expected ['math']; retrieved ['itertools', 'random', 'math'].
- How do I compute Euclidean distance? — expected ['math']; retrieved ['statistics', 'math', 'logging'].
- How can I generate Gaussian random numbers? — expected ['random']; retrieved ['secrets', 'random', 'statistics'].
- How do I derive a password key with PBKDF2? — expected ['hashlib']; retrieved ['secrets', 'hashlib', 'collections'].
- How do I hash an entire file? — expected ['hashlib']; retrieved ['re', 'pathlib', 'hashlib'].
- How can I choose using cryptographic randomness? — expected ['secrets']; retrieved ['hashlib', 'random', 'secrets'].
- How do I raise an error for a nonzero exit code? — expected ['subprocess']; retrieved ['argparse', 'pathlib', 'datetime'].
- How do I retrieve a worker exception? — expected ['concurrent.futures']; retrieved ['statistics', 'csv', 'concurrent.futures'].
- How can I assert a function raises an exception? — expected ['unittest']; retrieved ['json', 'sqlite3', 'concurrent.futures'].
