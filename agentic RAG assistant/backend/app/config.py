from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    app_name: str = "TEIR Lab — Text Mining and Semantic Embedding API"
    database_path: Path = Path(os.getenv("TEIR_DB_PATH", "data/teir.db"))
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-5.6-terra")
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
    embedding_backend: str = os.getenv("EMBEDDING_BACKEND", "local")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "Qwen/Qwen3-Embedding-0.6B")
    reranker_model: str = os.getenv("RERANKER_MODEL", "Qwen/Qwen3-Reranker-0.6B")
    classification_threshold: float = float(os.getenv("CLASSIFICATION_THRESHOLD", "0.45"))


settings = Settings()
