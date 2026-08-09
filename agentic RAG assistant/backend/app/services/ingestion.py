from __future__ import annotations

import io

from app.services.chunking import PageText


def extract_pages(raw: bytes, suffix: str) -> list[PageText]:
    if suffix in {"txt", "md", "html"}:
        return [PageText(raw.decode("utf-8", errors="replace"), None)]
    if suffix == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(raw))
        return [PageText(page.extract_text() or "", index) for index, page in enumerate(reader.pages, 1)]
    if suffix in {"docx", "pptx"}:
        return _extract_with_docling(raw, suffix)
    raise ValueError(f"Unsupported document type: {suffix}")


def _extract_with_docling(raw: bytes, suffix: str) -> list[PageText]:
    try:
        from docling.document_converter import DocumentConverter
    except ImportError as exc:
        raise RuntimeError("DOCX/PPTX parsing requires the optional Docling dependency") from exc

    import tempfile
    from pathlib import Path

    with tempfile.NamedTemporaryFile(suffix=f".{suffix}") as handle:
        handle.write(raw)
        handle.flush()
        result = DocumentConverter().convert(Path(handle.name))
        return [PageText(result.document.export_to_markdown(), None)]
