from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=4000)
    conversation_id: str = "demo-conversation"
    user_id: str = "demo-user"
    remember: bool = True


class Evidence(BaseModel):
    id: str
    title: str
    source_type: Literal["document", "system"]
    source_url: str | None = None
    excerpt: str
    page_number: int | None = None
    section: str | None = None
    category: str | None = None
    relevance: float = Field(ge=0, le=1)
    dense_score: float | None = Field(default=None, ge=0, le=1)
    sparse_score: float | None = Field(default=None, ge=0, le=1)
    reranker_score: float | None = Field(default=None, ge=0, le=1)
    retrieved_at: str


class TraceStep(BaseModel):
    id: str
    label: str
    detail: str
    status: Literal["complete", "running", "skipped"]
    duration_ms: int | None = None


class Verification(BaseModel):
    supported: bool
    citation_coverage: float = Field(ge=0, le=1)
    freshness_verified: bool
    missing_evidence: list[str] = Field(default_factory=list)
    retry_required: bool = False


class QueryRoute(BaseModel):
    category: str
    confidence: float = Field(ge=0, le=1)
    filter_applied: bool
    strategy: Literal["category-filtered", "global"]


class RetrievalSummary(BaseModel):
    dense_candidates: int = 0
    sparse_candidates: int = 0
    fused_candidates: int = 0
    reranked_candidates: int = 0
    latency_ms: int = 0


class ChatResponse(BaseModel):
    answer: str
    citations: list[Evidence]
    trace: list[TraceStep]
    verification: Verification
    retrieved_at: str
    model: str
    route: QueryRoute | None = None
    retrieval: RetrievalSummary | None = None


class Document(BaseModel):
    id: str
    title: str
    source_type: str
    chunk_count: int
    uploaded_at: str
    status: Literal["ready", "processing"] = "ready"
    size_label: str
    category: str = "Uncategorized"
    classification_confidence: float = Field(default=0, ge=0, le=1)
    language: str = "Unknown"
    keywords: list[str] = Field(default_factory=list)


class CorpusAnalytics(BaseModel):
    document_count: int
    chunk_count: int
    category_distribution: dict[str, int]
    average_chunks_per_document: float
    indexed_languages: dict[str, int]
    retrieval_mode: str
    embedding_model: str
    reranker_model: str


def iso_now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")
