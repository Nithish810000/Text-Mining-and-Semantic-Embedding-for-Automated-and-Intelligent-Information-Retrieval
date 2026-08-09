from app.services.chunking import chunk_text, normalize_text


def test_normalize_removes_noise() -> None:
    assert normalize_text("Hello   world\n\n\nagain") == "Hello world\n\nagain"


def test_chunking_preserves_content_and_bounds() -> None:
    text = "\n\n".join([f"Paragraph {index}. " + "useful evidence " * 20 for index in range(12)])
    chunks = chunk_text(text, chunk_size=300, overlap=40)
    assert len(chunks) > 3
    assert all(len(chunk) <= 320 for chunk in chunks)
    assert "Paragraph 0" in chunks[0]

