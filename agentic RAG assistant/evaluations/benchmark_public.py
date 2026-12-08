"""Compare actual retrieval components on the committed, versioned public corpus."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.chunking import PageText, structure_aware_chunks
from app.services.classification import PrototypeClassifier
from app.services.embeddings import HashingEmbedder
from app.services.retrieval import bm25_rank, diversify, reciprocal_rank_fusion, rerank


def document_ranking(items):
    result = []
    for _, chunk in items:
        if chunk["document_id"] not in result:
            result.append(chunk["document_id"])
    return result


def metrics(ranking, gold):
    positions = [i for i, d in enumerate(ranking, 1) if d in gold]
    dcg = sum(1 / math.log2(i + 1) for i in positions if i <= 10)
    ideal = sum(1 / math.log2(i + 1) for i in range(1, min(10, len(gold)) + 1))
    return {
        "recall_at_5": len(set(ranking[:5]) & set(gold)) / len(gold),
        "mrr": 1 / min(positions) if positions else 0,
        "ndcg_at_10": dcg / ideal if ideal else 0,
        "source_hit_at_1": float(bool(ranking and ranking[0] in gold)),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--embedding", choices=["hash", "model"], default="hash")
    args = parser.parse_args()
    dataset = json.loads((ROOT / "evaluations/datasets/public_python.json").read_text())
    chunks = []
    for doc in dataset["documents"]:
        raw = (ROOT / "evaluations" / doc["path"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != doc["sha256"]:
            raise ValueError("Corpus checksum mismatch: " + doc["id"])
        for i, c in enumerate(
            structure_aware_chunks(
                [PageText(raw.decode(), 1)], doc["title"], target_tokens=180
            )
        ):
            chunks.append(
                {
                    "id": f"{doc['id']}:{i}",
                    "document_id": doc["id"],
                    "title": doc["title"],
                    "content": c.content,
                    "contextual_content": c.contextual_content,
                    "section": c.section,
                    "category": "Software Engineering",
                }
            )
    if args.embedding == "model":
        from huggingface_hub import model_info
        from sentence_transformers import SentenceTransformer

        model_name = "sentence-transformers/all-MiniLM-L6-v2"
        revision = model_info(model_name).sha
        encoder = SentenceTransformer(
            model_name,
            revision=revision,
            trust_remote_code=False,
            device="cpu",
            model_kwargs={"use_safetensors": True},
        )
        encode = lambda texts: encoder.encode(
            texts, normalize_embeddings=True, show_progress_bar=True
        )
    else:
        model_name = "Local hashing baseline (384d)"
        revision = None
        encoder = HashingEmbedder()
        encode = lambda texts: np.array(encoder.encode(texts))
    started = time.perf_counter()
    vectors = np.array(encode([c["contextual_content"] for c in chunks]))
    queries = np.array(encode([q["query"] for q in dataset["queries"]]))
    encoding_seconds = time.perf_counter() - started
    classifier = PrototypeClassifier()
    modes = ["bm25", "dense", "hybrid", "hybrid_reranked", "classifier_hybrid_reranked"]
    results = {mode: [] for mode in modes}
    for n, case in enumerate(dataset["queries"]):
        query = case["query"]
        dense_scores = vectors @ queries[n]
        timings = {}
        rankings = {}
        started = time.perf_counter()
        dense = sorted(
            zip(dense_scores.tolist(), chunks), key=lambda x: x[0], reverse=True
        )[:30]
        rankings["dense"] = document_ranking(dense)
        timings["dense"] = (time.perf_counter() - started) * 1000
        started = time.perf_counter()
        sparse = bm25_rank(query, chunks, 30)
        rankings["bm25"] = document_ranking(sparse)
        timings["bm25"] = (time.perf_counter() - started) * 1000
        started = time.perf_counter()
        fused = reciprocal_rank_fusion(dense, sparse, limit=25)
        rankings["hybrid"] = document_ranking(fused)
        timings["hybrid"] = (
            timings["dense"] + timings["bm25"] + (time.perf_counter() - started) * 1000
        )
        prediction = classifier.predict(query)
        started = time.perf_counter()
        ranked = rerank(query, fused, prediction.category)
        rankings["hybrid_reranked"] = document_ranking(diversify(ranked, limit=20))
        timings["hybrid_reranked"] = (
            timings["hybrid"] + (time.perf_counter() - started) * 1000
        )
        # Match production routing: restrict only when the predicted category exists in the corpus.
        # This single-domain benchmark has Software Engineering documents only.
        filtered = (
            [c for c in chunks if c["category"] == prediction.category]
            if prediction.confidence >= 0.45
            else []
        )
        if filtered:
            ids = {c["id"] for c in filtered}
            d = [x for x in dense if x[1]["id"] in ids]
            s = [x for x in sparse if x[1]["id"] in ids]
            rankings["classifier_hybrid_reranked"] = document_ranking(
                diversify(
                    rerank(
                        query,
                        reciprocal_rank_fusion(d, s, limit=25),
                        prediction.category,
                    ),
                    limit=20,
                )
            )
        else:
            rankings["classifier_hybrid_reranked"] = rankings["hybrid_reranked"]
        timings["classifier_hybrid_reranked"] = timings["hybrid_reranked"]
        for mode in modes:
            results[mode].append(
                {
                    "id": case["id"],
                    "query": query,
                    "gold": case["relevant_documents"],
                    "ranking": rankings[mode][:10],
                    **metrics(rankings[mode], case["relevant_documents"]),
                    "ranking_ms": round(timings[mode], 3),
                }
            )
        if n % 20 == 0:
            print(f"Ranked {n + 1}/{len(dataset['queries'])}", flush=True)
    summaries = {}
    for mode, rows in results.items():
        summaries[mode] = {
            k: round(float(np.mean([r[k] for r in rows])), 4)
            for k in ["recall_at_5", "mrr", "ndcg_at_10", "source_hit_at_1"]
        }
        summaries[mode]["ranking_p50_ms"] = round(
            float(np.median([r["ranking_ms"] for r in rows])), 3
        )
        summaries[mode]["ranking_p95_ms"] = round(
            float(np.percentile([r["ranking_ms"] for r in rows], 95)), 3
        )
    report = {
        "dataset": "public_python.json",
        "query_count": len(dataset["queries"]),
        "documents": len(dataset["documents"]),
        "chunks": len(chunks),
        "embedding": model_name,
        "model_revision": revision,
        "encoding_seconds": round(encoding_seconds, 3),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "judgment_provenance": dataset["judgment_provenance"],
        "latency_scope": "Ranking only; batched encoding and corpus indexing measured separately. Not end-to-end API latency.",
        "answer_faithfulness": None,
        "citation_correctness": None,
        "limitations": [
            "AI-authored relevance judgments require independent human review.",
            "Single-domain, document-level relevance; not chunk-level or 15-category validation.",
            "No generated answers evaluated; source_hit_at_1 is not answer citation correctness.",
            "No test-set tuning performed. Reranker is the existing lexical heuristic, not a neural cross-encoder.",
        ],
        "summary": summaries,
        "results": results,
    }
    out = ROOT / "evaluations/results"
    out.mkdir(exist_ok=True)
    (out / f"public_{args.embedding}.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    lines = [
        "# Public-document retrieval benchmark",
        "",
        f"{report['query_count']} AI-authored queries; {report['documents']} CPython v3.13.0 documents; {len(chunks)} chunks.",
        "",
        f"Encoder: `{model_name}`; revision: `{revision}`.",
        "",
        "| Method | Recall@5 | MRR | nDCG@10 | Source hit@1 | Ranking p95 ms |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for mode, s in summaries.items():
        lines.append(
            f"| {mode} | {s['recall_at_5']} | {s['mrr']} | {s['ndcg_at_10']} | {s['source_hit_at_1']} | {s['ranking_p95_ms']} |"
        )
    lines += [
        "",
        "## Limits",
        *["- " + l for l in report["limitations"]],
        "",
        report["latency_scope"],
        f"Batched document/query encoding: {encoding_seconds:.2f} seconds.",
        "",
        "## Failure examples",
    ]
    for row in results["hybrid_reranked"]:
        if not row["source_hit_at_1"]:
            lines.append(
                f"- {row['query']} — expected {row['gold']}; retrieved {row['ranking'][:3]}."
            )
    (out / f"public_{args.embedding}.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    main()
