from pathlib import Path

import pytest

from app.agent.pipeline import ResearchAgent
from app.config import Settings
from app.db.repository import Repository
from app.models import ChatRequest
from app.services.chunking import PageText, structure_aware_chunks
from app.services.embeddings import HashingEmbedder


@pytest.mark.asyncio
async def test_research_question_returns_classifier_route_and_citation(tmp_path: Path) -> None:
    repository = Repository(tmp_path / "test.db")
    repository.initialize()
    embedder = HashingEmbedder()
    chunks = structure_aware_chunks(
        [PageText("REGULARIZATION\n\nDropout and early stopping reduce overfitting in machine learning models.", 12)],
        "Machine Learning.pdf",
    )
    repository.create_document(
        "demo-user", "Machine Learning.pdf", "PDF", 1024, chunks,
        category="Artificial Intelligence", classification_confidence=.93, language="English",
        embeddings=embedder.encode([chunk.contextual_content for chunk in chunks]),
    )
    agent = ResearchAgent(repository, Settings(database_path=tmp_path / "test.db", openai_api_key=None), embedder=embedder)

    response = await agent.run(ChatRequest(message="Which machine learning techniques reduce overfitting?"))

    assert response.route is not None
    assert response.route.category == "Artificial Intelligence"
    assert response.citations
    assert response.citations[0].page_number == 12
    assert "[1]" in response.answer
    assert response.verification.supported is True


@pytest.mark.asyncio
async def test_no_evidence_returns_grounded_refusal(tmp_path: Path) -> None:
    repository = Repository(tmp_path / "empty.db")
    repository.initialize()
    agent = ResearchAgent(repository, Settings(database_path=tmp_path / "empty.db", openai_api_key=None))

    response = await agent.run(ChatRequest(message="Explain quantum error correction."))

    assert not response.citations
    assert "couldn’t find sufficient evidence" in response.answer
    assert response.verification.supported is False
