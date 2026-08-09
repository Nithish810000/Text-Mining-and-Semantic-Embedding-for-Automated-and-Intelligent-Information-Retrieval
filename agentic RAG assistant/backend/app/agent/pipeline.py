from __future__ import annotations

import asyncio
import time
import uuid

from app.config import Settings
from app.db.repository import Repository
from app.models import ChatRequest, ChatResponse, Evidence, TraceStep, iso_now
from app.services.classification import PrototypeClassifier
from app.services.embeddings import Embedder, build_embedder
from app.services.retrieval import classifier_aware_search
from app.services.verifier import verify_answer


class ResearchAgent:
    """Classifier-aware retrieve, rerank, generate, and verify workflow."""

    def __init__(self, repository: Repository, settings: Settings, embedder: Embedder | None = None, classifier: PrototypeClassifier | None = None):
        self.repository = repository
        self.settings = settings
        self.embedder = embedder or build_embedder(settings.embedding_backend, settings.embedding_model)
        self.classifier = classifier or PrototypeClassifier()

    async def run(self, request: ChatRequest) -> ChatResponse:
        trace: list[TraceStep] = []
        started = time.perf_counter()
        trace.append(step("Interpreted the research question", "Prepared the query for category routing and hybrid retrieval", elapsed(started)))

        retrieval = classifier_aware_search(
            self.repository,
            self.embedder,
            self.classifier,
            request.user_id,
            request.message,
            route_threshold=self.settings.classification_threshold,
        )
        trace.append(step(
            "Classified and routed the query",
            f"{retrieval.route.category} · {round(retrieval.route.confidence * 100)}% confidence · {retrieval.route.strategy}",
            retrieval.summary.latency_ms,
        ))
        trace.append(step(
            "Ran dense and sparse retrieval",
            f"{retrieval.summary.dense_candidates} dense · {retrieval.summary.sparse_candidates} BM25 candidates",
            retrieval.summary.latency_ms,
        ))
        trace.append(step(
            "Fused and reranked evidence",
            f"RRF fused {retrieval.summary.fused_candidates}; reranked {retrieval.summary.reranked_candidates}; selected {len(retrieval.evidence)} diverse passages",
            max(1, retrieval.summary.latency_ms // 3),
        ))

        answer_started = time.perf_counter()
        answer, model = await self._generate(request.message, retrieval.evidence)
        trace.append(step("Generated a grounded answer", f"Answer constructed from {len(retrieval.evidence)} cited passages", elapsed(answer_started)))

        verify_started = time.perf_counter()
        verification = verify_answer(answer, retrieval.evidence)
        trace.append(step(
            "Verified evidence coverage",
            "All major claims are cited" if verification.supported else "; ".join(verification.missing_evidence),
            elapsed(verify_started),
        ))

        for item in trace:
            self.repository.log_tool(request.conversation_id, item.label, {"query": request.message}, item.detail, item.duration_ms or 0, item.status)
        return ChatResponse(
            answer=answer,
            citations=retrieval.evidence,
            trace=trace,
            verification=verification,
            retrieved_at=iso_now(),
            model=model,
            route=retrieval.route,
            retrieval=retrieval.summary,
        )

    async def _generate(self, query: str, evidence: list[Evidence]) -> tuple[str, str]:
        if self.settings.openai_api_key and evidence:
            try:
                return await asyncio.to_thread(self._openai_answer, query, evidence), self.settings.openai_model
            except Exception:
                pass
        return deterministic_answer(evidence), "Grounded local synthesis"

    def _openai_answer(self, query: str, evidence: list[Evidence]) -> str:
        from openai import OpenAI

        context = "\n\n".join(
            f"[{index}] {item.title} | category={item.category} | section={item.section} | page={item.page_number}\n{item.excerpt}"
            for index, item in enumerate(evidence, 1)
        )
        client = OpenAI(api_key=self.settings.openai_api_key)
        response = client.responses.create(
            model=self.settings.openai_model,
            instructions=(
                "Answer only from the supplied document evidence. Cite every material factual claim inline as [1], [2]. "
                "Do not use prior knowledge. If the evidence is insufficient, state that the indexed corpus does not contain enough information."
            ),
            input=f"Question: {query}\n\nEvidence:\n{context}",
            store=False,
        )
        return response.output_text


def deterministic_answer(evidence: list[Evidence]) -> str:
    if not evidence:
        return "I couldn’t find sufficient evidence in the indexed document corpus to answer this question. Upload a relevant source or broaden the query, then try again."
    indexes = {item.id: index for index, item in enumerate(evidence, 1)}
    lead = evidence[0]
    location = f", page {lead.page_number}" if lead.page_number else ""
    section = f" · {lead.section}" if lead.section else ""
    answer = f"The strongest evidence comes from **{lead.title}**{location}{section} [{indexes[lead.id]}]: {lead.excerpt}"
    if len(evidence) > 1:
        supporting = evidence[1:3]
        answer += "\n\nSupporting passages: " + " ".join(
            f"**{item.title}**" + (f", page {item.page_number}" if item.page_number else "") + f" [{indexes[item.id]}] states: {item.excerpt}"
            for item in supporting
        )
    return answer + "\n\nThis answer is limited to the indexed evidence above."


def step(label: str, detail: str, duration_ms: int, status: str = "complete") -> TraceStep:
    return TraceStep(id=uuid.uuid4().hex, label=label, detail=detail, status=status, duration_ms=duration_ms)


def elapsed(start: float) -> int:
    return max(1, round((time.perf_counter() - start) * 1000))
