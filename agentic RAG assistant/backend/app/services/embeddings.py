from __future__ import annotations

import hashlib
import math
import re
from functools import lru_cache
from typing import Protocol


class Embedder(Protocol):
    name: str

    def encode(self, texts: list[str]) -> list[list[float]]: ...


class HashingEmbedder:
    """Offline dense baseline using stable token and character n-gram hashing."""

    name = "Local hashing baseline (384d)"

    def __init__(self, dimensions: int = 384):
        self.dimensions = dimensions

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [self._encode_one(text) for text in texts]

    def _encode_one(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        normalized = re.sub(r"\s+", " ", text.lower()).strip()
        features = re.findall(r"[a-z0-9+#.-]{2,}", normalized)
        compact = re.sub(r"[^a-z0-9 ]", "", normalized)
        features.extend(compact[index : index + 3] for index in range(max(0, len(compact) - 2)) if " " not in compact[index : index + 3])
        for feature in features:
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            bucket = int.from_bytes(digest[:4], "little") % self.dimensions
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[bucket] += sign
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector] if norm else vector


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name)
        self.name = model_name

    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [vector.tolist() for vector in vectors]


@lru_cache(maxsize=2)
def build_embedder(backend: str = "local", model_name: str = "Qwen/Qwen3-Embedding-0.6B") -> Embedder:
    if backend == "sentence-transformers":
        return SentenceTransformerEmbedder(model_name)
    return HashingEmbedder()


def cosine(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    value = sum(a * b for a, b in zip(left, right))
    return max(0.0, min(1.0, value))
