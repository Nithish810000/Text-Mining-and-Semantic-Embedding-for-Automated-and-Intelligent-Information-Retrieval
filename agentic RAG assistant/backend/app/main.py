from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.agent.pipeline import ResearchAgent
from app.config import settings
from app.db.repository import Repository
from app.models import ChatRequest, ChatResponse, CorpusAnalytics, Document
from app.services.chunking import structure_aware_chunks
from app.services.classification import PrototypeClassifier
from app.services.embeddings import build_embedder
from app.services.ingestion import extract_pages
from app.services.text_mining import mine_document


repository = Repository(settings.database_path)
embedder = build_embedder(settings.embedding_backend, settings.embedding_model)
classifier = PrototypeClassifier()
agent = ResearchAgent(repository, settings, embedder, classifier)


@asynccontextmanager
async def lifespan(_: FastAPI):
    repository.initialize()
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "teir-document-intelligence-api"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    return await agent.run(request)


@app.get("/api/documents", response_model=list[Document])
def list_documents(user_id: str = "demo-user") -> list[Document]:
    return repository.list_documents(user_id)


@app.post("/api/documents", response_model=Document, status_code=201)
async def create_document(file: UploadFile = File(...), user_id: str = Form("demo-user")) -> Document:
    if not file.filename:
        raise HTTPException(400, "A filename is required")
    suffix = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "txt"
    if suffix not in {"pdf", "txt", "md", "html", "docx", "pptx"}:
        raise HTTPException(415, "Supported formats are PDF, DOCX, PPTX, TXT, Markdown, and HTML")
    raw = await file.read()
    if len(raw) > 15 * 1024 * 1024:
        raise HTTPException(413, "Files must be 15 MB or smaller")
    try:
        pages = extract_pages(raw, suffix)
    except Exception as exc:
        raise HTTPException(422, f"Could not extract text: {exc}") from exc
    text = "\n\n".join(page.text for page in pages)
    profile = mine_document(text)
    classification = classifier.predict(f"{file.filename}\n{profile.clean_text[:24000]}")
    chunks = structure_aware_chunks(pages, file.filename)
    if not chunks:
        raise HTTPException(422, "No readable text was found")
    vectors = embedder.encode([chunk.contextual_content for chunk in chunks])
    return repository.create_document(
        user_id, file.filename, suffix.upper(), len(raw), chunks,
        category=classification.category,
        classification_confidence=classification.confidence,
        language=profile.language,
        keywords=profile.keywords,
        embeddings=vectors,
        metadata={"word_count": profile.word_count, "duplicate_ratio": profile.duplicate_ratio},
    )


@app.get("/api/analytics", response_model=CorpusAnalytics)
def analytics(user_id: str = "demo-user") -> CorpusAnalytics:
    return repository.analytics(user_id, embedder.name, settings.reranker_model)

