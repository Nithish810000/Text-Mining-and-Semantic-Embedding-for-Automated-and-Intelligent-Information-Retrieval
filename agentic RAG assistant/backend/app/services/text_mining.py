from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass


STOPWORDS = {
    "a", "about", "after", "all", "also", "an", "and", "are", "as", "at", "be",
    "been", "but", "by", "can", "for", "from", "has", "have", "how", "in", "into",
    "is", "it", "its", "may", "more", "not", "of", "on", "or", "our", "such", "than",
    "that", "the", "their", "these", "this", "to", "using", "was", "were", "which",
    "with", "within", "we", "you",
}


@dataclass(frozen=True)
class DocumentProfile:
    raw_text: str
    clean_text: str
    language: str
    keywords: list[str]
    word_count: int
    duplicate_ratio: float


def normalize_document(text: str) -> str:
    """Remove extraction noise while preserving natural sentences and section breaks."""
    text = text.replace("\x00", " ").replace("\u00ad", "")
    text = re.sub(r"(?<=\w)-\n(?=\w)", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def mine_document(text: str, keyword_limit: int = 8) -> DocumentProfile:
    clean = normalize_document(text)
    words = lexical_tokens(clean)
    phrases = extract_keyphrases(clean, keyword_limit)
    paragraphs = [re.sub(r"\s+", " ", item).strip().lower() for item in re.split(r"\n\s*\n", clean) if item.strip()]
    duplicate_ratio = 0.0 if not paragraphs else 1 - (len(set(paragraphs)) / len(paragraphs))
    return DocumentProfile(
        raw_text=text,
        clean_text=clean,
        language=detect_language(clean),
        keywords=phrases,
        word_count=len(words),
        duplicate_ratio=round(duplicate_ratio, 3),
    )


def lexical_tokens(text: str) -> list[str]:
    return [token for token in re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{1,}", text.lower()) if token not in STOPWORDS]


def extract_keyphrases(text: str, limit: int = 8) -> list[str]:
    tokens = lexical_tokens(text)
    if not tokens:
        return []
    counts = Counter(tokens)
    bigrams = Counter(
        f"{left} {right}"
        for left, right in zip(tokens, tokens[1:])
        if left != right and counts[left] > 1 and counts[right] > 1
    )
    ranked_phrases = [phrase for phrase, count in bigrams.most_common(limit) if count > 1]
    ranked_terms = [term for term, _ in counts.most_common(limit * 2) if len(term) > 3]
    output: list[str] = []
    for item in [*ranked_phrases, *ranked_terms]:
        if item not in output and not any(item in existing or existing in item for existing in output):
            output.append(item)
        if len(output) >= limit:
            break
    return output


def detect_language(text: str) -> str:
    if not text.strip():
        return "Unknown"
    tamil = len(re.findall(r"[\u0B80-\u0BFF]", text))
    devanagari = len(re.findall(r"[\u0900-\u097F]", text))
    malayalam = len(re.findall(r"[\u0D00-\u0D7F]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    detected = max(((tamil, "Tamil"), (devanagari, "Hindi"), (malayalam, "Malayalam"), (latin, "English")))
    return detected[1] if detected[0] else "Unknown"
