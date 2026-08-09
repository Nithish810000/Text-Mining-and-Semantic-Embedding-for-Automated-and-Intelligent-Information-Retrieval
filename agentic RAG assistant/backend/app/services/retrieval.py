from __future__ import annotations

import json
import math
import re
import time
from collections import Counter
from dataclasses import dataclass
from typing import Iterable

from app.db.repository import Repository
from app.models import Evidence, QueryRoute, RetrievalSummary, iso_now
from app.services.classification import PrototypeClassifier
from app.services.embeddings import Embedder, cosine
from app.services.text_mining import lexical_tokens


@dataclass(frozen=True)
class RetrievalResult:
    evidence: list[Evidence]
    route: QueryRoute
    summary: RetrievalSummary


def classifier_aware_search(
    repository: Repository,
    embedder: Embedder,
    classifier: PrototypeClassifier,
    user_id: str,
    query: str,
    *,
    route_threshold: float = 0.45,
    final_limit: int = 6,
) -> RetrievalResult:
    started = time.perf_counter()
    prediction = classifier.predict(query)
    category_chunks = repository.all_chunks(user_id, prediction.category) if prediction.confidence >= route_threshold else []
    filter_applied = bool(category_chunks)
    chunks = category_chunks if filter_applied else repository.all_chunks(user_id)
    route = QueryRoute(
        category=prediction.category,
        confidence=prediction.confidence,
        filter_applied=filter_applied,
        strategy="category-filtered" if filter_applied else "global",
    )
    if not chunks:
        return RetrievalResult([], route, RetrievalSummary(latency_ms=elapsed(started)))

    query_vector = embedder.encode([query])[0]
    missing = [chunk for chunk in chunks if not chunk.get("embedding")]
    generated = embedder.encode([str(chunk.get("contextual_content") or chunk["content"]) for chunk in missing]) if missing else []
    generated_by_id = {str(chunk["id"]): vector for chunk, vector in zip(missing, generated)}

    dense_ranked = sorted(
        (
            (cosine(query_vector, chunk.get("embedding") or generated_by_id.get(str(chunk["id"]), [])), chunk)
            for chunk in chunks
        ),
        key=lambda item: item[0],
        reverse=True,
    )[:30]
    sparse_ranked = bm25_rank(query, chunks, limit=30)
    fused = reciprocal_rank_fusion(dense_ranked, sparse_ranked, limit=25)
    reranked = rerank(query, fused, prediction.category)[:20]
    selected = diversify(reranked, limit=final_limit)

    dense_scores = {str(chunk["id"]): score for score, chunk in dense_ranked}
    sparse_scores = normalize_scores(sparse_ranked)
    evidence = [
        to_evidence(chunk, score, dense_scores.get(str(chunk["id"]), 0), sparse_scores.get(str(chunk["id"]), 0), query)
        for score, chunk in selected
        if score > 0.03
    ]
    summary = RetrievalSummary(
        dense_candidates=len(dense_ranked),
        sparse_candidates=len(sparse_ranked),
        fused_candidates=len(fused),
        reranked_candidates=len(reranked),
        latency_ms=elapsed(started),
    )
    return RetrievalResult(evidence, route, summary)


def bm25_rank(query: str, chunks: list[dict[str, object]], limit: int) -> list[tuple[float, dict[str, object]]]:
    query_tokens = lexical_tokens(query)
    documents = [lexical_tokens(str(chunk.get("contextual_content") or chunk["content"])) for chunk in chunks]
    if not query_tokens or not documents:
        return []
    frequencies = Counter(token for document in documents for token in set(document))
    average_length = sum(len(document) for document in documents) / max(1, len(documents))
    k1, b = 1.5, 0.75
    scored: list[tuple[float, dict[str, object]]] = []
    for chunk, tokens in zip(chunks, documents):
        counts = Counter(tokens)
        score = 0.0
        for token in query_tokens:
            document_frequency = frequencies.get(token, 0)
            if not document_frequency:
                continue
            inverse = math.log(1 + (len(documents) - document_frequency + 0.5) / (document_frequency + 0.5))
            frequency = counts[token]
            denominator = frequency + k1 * (1 - b + b * len(tokens) / max(1, average_length))
            score += inverse * (frequency * (k1 + 1)) / denominator
        if score > 0:
            scored.append((score, chunk))
    return sorted(scored, key=lambda item: item[0], reverse=True)[:limit]


def reciprocal_rank_fusion(
    dense: list[tuple[float, dict[str, object]]],
    sparse: list[tuple[float, dict[str, object]]],
    *,
    limit: int,
    k: int = 60,
) -> list[tuple[float, dict[str, object]]]:
    scores: dict[str, float] = {}
    records: dict[str, dict[str, object]] = {}
    for ranking in (dense, sparse):
        for rank, (_, chunk) in enumerate(ranking, 1):
            chunk_id = str(chunk["id"])
            records[chunk_id] = chunk
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (k + rank)
    return [(score, records[chunk_id]) for chunk_id, score in sorted(scores.items(), key=lambda item: item[1], reverse=True)[:limit]]


def rerank(query: str, candidates: list[tuple[float, dict[str, object]]], category: str) -> list[tuple[float, dict[str, object]]]:
    query_tokens = lexical_tokens(query)
    query_set = set(query_tokens)
    maximum_fusion = max((score for score, _ in candidates), default=1)
    output: list[tuple[float, dict[str, object]]] = []
    for fusion, chunk in candidates:
        content = str(chunk.get("contextual_content") or chunk["content"])
        content_tokens = lexical_tokens(content)
        content_set = set(content_tokens)
        coverage = len(query_set & content_set) / max(1, len(query_set))
        phrase_bonus = 0.12 if query.lower() in content.lower() else 0.0
        section = str(chunk.get("section") or "").lower()
        heading_bonus = min(0.12, len(query_set & set(lexical_tokens(section))) * 0.04)
        category_bonus = 0.08 if chunk.get("category") == category else 0.0
        proximity = proximity_score(query_tokens, content_tokens)
        score = 0.28 * (fusion / maximum_fusion) + 0.36 * coverage + 0.16 * proximity + phrase_bonus + heading_bonus + category_bonus
        output.append((min(0.99, score), chunk))
    return sorted(output, key=lambda item: item[0], reverse=True)


def diversify(ranked: list[tuple[float, dict[str, object]]], limit: int) -> list[tuple[float, dict[str, object]]]:
    selected: list[tuple[float, dict[str, object]]] = []
    signatures: list[set[str]] = []
    per_document: Counter[str] = Counter()
    for item in ranked:
        score, chunk = item
        signature = set(lexical_tokens(str(chunk["content"])))
        document_id = str(chunk["document_id"])
        if per_document[document_id] >= 3:
            continue
        if any(jaccard(signature, previous) > 0.82 for previous in signatures):
            continue
        selected.append(item)
        signatures.append(signature)
        per_document[document_id] += 1
        if len(selected) >= limit:
            break
    return selected


def to_evidence(
    chunk: dict[str, object],
    reranker_score: float,
    dense_score: float,
    sparse_score: float,
    query: str,
) -> Evidence:
    parent = str(chunk.get("parent_content") or chunk["content"])
    return Evidence(
        id=str(chunk["id"]), title=str(chunk["title"]), source_type="document",
        excerpt=excerpt(parent, lexical_tokens(query)), page_number=chunk.get("page_number"),
        section=str(chunk["section"]) if chunk.get("section") else None,
        category=str(chunk.get("category") or "Uncategorized"), relevance=round(reranker_score, 3),
        dense_score=round(dense_score, 3), sparse_score=round(sparse_score, 3),
        reranker_score=round(reranker_score, 3), retrieved_at=iso_now(),
    )


def normalize_scores(ranked: list[tuple[float, dict[str, object]]]) -> dict[str, float]:
    maximum = max((score for score, _ in ranked), default=0)
    return {str(chunk["id"]): score / maximum if maximum else 0 for score, chunk in ranked}


def proximity_score(query_tokens: list[str], content_tokens: list[str]) -> float:
    positions = [index for index, token in enumerate(content_tokens) if token in set(query_tokens)]
    if len(positions) < 2:
        return 1.0 if positions else 0.0
    span = max(positions) - min(positions) + 1
    return min(1.0, len(set(query_tokens)) / span)


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / max(1, len(left | right))


def excerpt(content: str, query_tokens: Iterable[str], max_length: int = 620) -> str:
    lowered = content.lower()
    positions = [lowered.find(token) for token in query_tokens if lowered.find(token) >= 0]
    start = max(0, min(positions) - 120) if positions else 0
    result = content[start : start + max_length].strip()
    if start:
        result = "…" + result
    if start + max_length < len(content):
        result += "…"
    return result


def elapsed(start: float) -> int:
    return max(1, round((time.perf_counter() - start) * 1000))
