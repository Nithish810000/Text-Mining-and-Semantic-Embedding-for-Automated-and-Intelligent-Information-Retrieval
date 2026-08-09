from pathlib import Path

from app.db.repository import Repository
from app.services.chunking import PageText, structure_aware_chunks
from app.services.classification import PrototypeClassifier
from app.services.embeddings import HashingEmbedder
from app.services.retrieval import classifier_aware_search
from app.services.text_mining import mine_document


def test_text_mining_and_structure_are_preserved() -> None:
    page = PageText(
        "REGULARIZATION\n\nDropout reduces co-adaptation in neural networks. " * 18,
        page_number=7,
    )
    profile = mine_document(page.text)
    chunks = structure_aware_chunks([page], "ML handbook", target_tokens=45, overlap_tokens=8)

    assert profile.language == "English"
    assert profile.keywords
    assert len(chunks) > 1
    assert chunks[0].section == "REGULARIZATION"
    assert chunks[0].page_number == 7
    assert "Document: ML handbook" in chunks[0].contextual_content
    assert chunks[0].parent_content


def test_classifier_aware_hybrid_search_routes_and_cites(tmp_path: Path) -> None:
    repository = Repository(tmp_path / "rag.db")
    repository.initialize()
    embedder = HashingEmbedder()
    classifier = PrototypeClassifier()
    chunks = structure_aware_chunks(
        [PageText("TRANSACTIONS\n\nSerializable isolation prevents conflicting concurrent transactions from producing invalid database state.", 4)],
        "Database guide.pdf",
        target_tokens=80,
    )
    repository.create_document(
        "demo-user", "Database guide.pdf", "PDF", 1024, chunks,
        category="Databases", classification_confidence=.92, language="English",
        keywords=["transaction isolation"], embeddings=embedder.encode([chunk.contextual_content for chunk in chunks]),
    )

    result = classifier_aware_search(
        repository, embedder, classifier, "demo-user",
        "Explain isolation levels in database transactions",
    )

    assert result.route.category == "Databases"
    assert result.route.filter_applied is True
    assert result.evidence
    assert result.evidence[0].page_number == 4
    assert result.evidence[0].dense_score is not None
    assert result.evidence[0].sparse_score is not None
    assert result.summary.fused_candidates >= 1
