from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from app.models import CorpusAnalytics, Document, iso_now
from app.services.chunking import ChunkDraft


class Repository:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connection() as db:
            db.executescript(
                """
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS documents (
                  id TEXT PRIMARY KEY, user_id TEXT NOT NULL, title TEXT NOT NULL,
                  source_type TEXT NOT NULL, size_bytes INTEGER NOT NULL DEFAULT 0,
                  uploaded_at TEXT NOT NULL, metadata TEXT NOT NULL DEFAULT '{}',
                  category TEXT NOT NULL DEFAULT 'Uncategorized',
                  classification_confidence REAL NOT NULL DEFAULT 0,
                  language TEXT NOT NULL DEFAULT 'Unknown', keywords TEXT NOT NULL DEFAULT '[]'
                );
                CREATE TABLE IF NOT EXISTS document_chunks (
                  id TEXT PRIMARY KEY, document_id TEXT NOT NULL, content TEXT NOT NULL,
                  chunk_index INTEGER NOT NULL, page_number INTEGER,
                  token_count INTEGER NOT NULL, metadata TEXT NOT NULL DEFAULT '{}',
                  contextual_content TEXT NOT NULL DEFAULT '', parent_content TEXT NOT NULL DEFAULT '',
                  section TEXT, embedding TEXT NOT NULL DEFAULT '[]',
                  FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS tool_runs (
                  id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL, tool_name TEXT NOT NULL,
                  input TEXT NOT NULL, output_summary TEXT NOT NULL, status TEXT NOT NULL,
                  latency_ms INTEGER NOT NULL, created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS chunks_document_idx ON document_chunks(document_id);
                """
            )
            self._migrate_columns(db)
            db.execute("CREATE INDEX IF NOT EXISTS documents_category_idx ON documents(user_id, category)")

    @staticmethod
    def _migrate_columns(db: sqlite3.Connection) -> None:
        additions = {
            "documents": {
                "category": "TEXT NOT NULL DEFAULT 'Uncategorized'",
                "classification_confidence": "REAL NOT NULL DEFAULT 0",
                "language": "TEXT NOT NULL DEFAULT 'Unknown'",
                "keywords": "TEXT NOT NULL DEFAULT '[]'",
            },
            "document_chunks": {
                "contextual_content": "TEXT NOT NULL DEFAULT ''",
                "parent_content": "TEXT NOT NULL DEFAULT ''",
                "section": "TEXT",
                "embedding": "TEXT NOT NULL DEFAULT '[]'",
            },
        }
        for table, columns in additions.items():
            existing = {row[1] for row in db.execute(f"PRAGMA table_info({table})").fetchall()}
            for column, declaration in columns.items():
                if column not in existing:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")

    def create_document(
        self,
        user_id: str,
        title: str,
        source_type: str,
        size_bytes: int,
        chunks: list[ChunkDraft] | list[str],
        *,
        category: str = "Uncategorized",
        classification_confidence: float = 0,
        language: str = "Unknown",
        keywords: list[str] | None = None,
        embeddings: list[list[float]] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Document:
        document_id = uuid.uuid4().hex
        now = iso_now()
        keywords = keywords or []
        normalized: list[ChunkDraft] = [
            item if isinstance(item, ChunkDraft) else ChunkDraft(item, item, item, None, None, max(1, len(item.split())))
            for item in chunks
        ]
        embeddings = embeddings or [[] for _ in normalized]
        with self.connection() as db:
            db.execute(
                """INSERT INTO documents
                   (id, user_id, title, source_type, size_bytes, uploaded_at, metadata, category,
                    classification_confidence, language, keywords)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (document_id, user_id, title, source_type, size_bytes, now, json.dumps(metadata or {}), category, classification_confidence, language, json.dumps(keywords)),
            )
            db.executemany(
                """INSERT INTO document_chunks
                   (id, document_id, content, chunk_index, page_number, token_count, metadata,
                    contextual_content, parent_content, section, embedding)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (uuid.uuid4().hex, document_id, chunk.content, index, chunk.page_number, chunk.token_count, "{}", chunk.contextual_content, chunk.parent_content, chunk.section, json.dumps(embeddings[index]))
                    for index, chunk in enumerate(normalized)
                ],
            )
        return Document(id=document_id, title=title, source_type=source_type, chunk_count=len(normalized), uploaded_at="Just now", size_label=format_size(size_bytes), category=category, classification_confidence=classification_confidence, language=language, keywords=keywords)

    def list_documents(self, user_id: str) -> list[Document]:
        with self.connection() as db:
            rows = db.execute(
                """SELECT d.*, COUNT(c.id) AS chunk_count FROM documents d
                   LEFT JOIN document_chunks c ON c.document_id = d.id
                   WHERE d.user_id = ? GROUP BY d.id ORDER BY d.uploaded_at DESC""",
                (user_id,),
            ).fetchall()
        return [self._document_from_row(row) for row in rows]

    def all_chunks(self, user_id: str, category: str | None = None) -> list[dict[str, Any]]:
        category_clause = " AND d.category = ?" if category else ""
        parameters: tuple[str, ...] = (user_id, category) if category else (user_id,)
        with self.connection() as db:
            rows = db.execute(
                f"""SELECT c.*, d.title, d.uploaded_at, d.category, d.classification_confidence,
                            d.language, d.keywords
                    FROM document_chunks c JOIN documents d ON d.id = c.document_id
                    WHERE d.user_id = ?{category_clause}""",
                parameters,
            ).fetchall()
        output = []
        for row in rows:
            item = dict(row)
            try:
                item["embedding"] = json.loads(item.get("embedding") or "[]")
            except json.JSONDecodeError:
                item["embedding"] = []
            output.append(item)
        return output

    def analytics(self, user_id: str, embedding_model: str, reranker_model: str) -> CorpusAnalytics:
        with self.connection() as db:
            totals = db.execute(
                """SELECT COUNT(DISTINCT d.id) document_count, COUNT(c.id) chunk_count
                   FROM documents d LEFT JOIN document_chunks c ON c.document_id = d.id
                   WHERE d.user_id = ?""",
                (user_id,),
            ).fetchone()
            categories = db.execute("SELECT category, COUNT(*) count FROM documents WHERE user_id = ? GROUP BY category ORDER BY count DESC", (user_id,)).fetchall()
            languages = db.execute("SELECT language, COUNT(*) count FROM documents WHERE user_id = ? GROUP BY language ORDER BY count DESC", (user_id,)).fetchall()
        document_count = int(totals["document_count"] or 0)
        chunk_count = int(totals["chunk_count"] or 0)
        return CorpusAnalytics(
            document_count=document_count,
            chunk_count=chunk_count,
            category_distribution={row["category"]: row["count"] for row in categories},
            average_chunks_per_document=round(chunk_count / document_count, 1) if document_count else 0,
            indexed_languages={row["language"]: row["count"] for row in languages},
            retrieval_mode="Dense + BM25 + RRF + reranking",
            embedding_model=embedding_model,
            reranker_model=reranker_model,
        )

    @staticmethod
    def _document_from_row(row: sqlite3.Row) -> Document:
        try:
            keywords = json.loads(row["keywords"] or "[]")
        except (json.JSONDecodeError, IndexError):
            keywords = []
        return Document(
            id=row["id"], title=row["title"], source_type=row["source_type"], chunk_count=row["chunk_count"],
            uploaded_at=row["uploaded_at"], size_label=format_size(row["size_bytes"]), category=row["category"],
            classification_confidence=row["classification_confidence"], language=row["language"], keywords=keywords,
        )

    def log_tool(self, conversation_id: str, name: str, payload: dict[str, Any], summary: str, latency_ms: int, status: str = "complete") -> None:
        with self.connection() as db:
            db.execute("INSERT INTO tool_runs VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (uuid.uuid4().hex, conversation_id, name, json.dumps(payload), summary, status, latency_ms, iso_now()))


def format_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{round(size / 1024)} KB"
    return f"{size / (1024 * 1024):.1f} MB"

