from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from app.services.text_mining import lexical_tokens


CATEGORY_PROTOTYPES: dict[str, str] = {
    "Artificial Intelligence": "artificial intelligence machine learning deep learning neural network transformer embedding language model computer vision classification regression overfitting training inference algorithm",
    "Cybersecurity": "cybersecurity security malware phishing intrusion vulnerability encryption authentication threat attack firewall network malicious ransomware",
    "Data Science": "data science analytics statistics dataset visualization pandas feature engineering prediction clustering experiment metrics",
    "Cloud Computing": "cloud computing aws azure gcp container kubernetes serverless deployment distributed infrastructure scalability virtualization",
    "Software Engineering": "software engineering programming code architecture testing development api framework requirements design pattern version control",
    "Databases": "database sql transaction query relational nosql schema index storage consistency isolation postgres mysql",
    "Internet of Things": "internet things iot sensor embedded device mqtt edge esp32 microcontroller telemetry actuator",
    "Healthcare": "healthcare medicine clinical patient diagnosis treatment disease medical hospital drug public health",
    "Finance": "finance financial banking investment market stock revenue accounting risk insurance portfolio economy",
    "Legal": "legal law court regulation compliance contract statute policy rights legislation case",
    "Education": "education learning student teaching curriculum school university assessment pedagogy classroom",
    "Science & Research": "research science study experiment paper methodology results hypothesis literature analysis findings",
    "Business": "business company management strategy customer sales marketing operations product revenue organization",
    "Politics": "politics government election parliament president public policy party minister democracy",
    "Sports": "sports game player team tournament score football cricket basketball coach championship",
}


@dataclass(frozen=True)
class ClassificationResult:
    category: str
    confidence: float
    alternatives: list[tuple[str, float]]


class PrototypeClassifier:
    """Deterministic zero-setup classifier; replaceable by the Qwen+LinearSVC adapter."""

    def __init__(self, prototypes: dict[str, str] | None = None):
        self.prototypes = prototypes or CATEGORY_PROTOTYPES
        self.vectors = {name: Counter(lexical_tokens(description)) for name, description in self.prototypes.items()}

    def predict(self, text: str) -> ClassificationResult:
        query = Counter(lexical_tokens(text))
        if not query:
            return ClassificationResult("Uncategorized", 0.0, [])
        raw = [(name, self._cosine(query, vector)) for name, vector in self.vectors.items()]
        raw.sort(key=lambda item: item[1], reverse=True)
        if raw[0][1] == 0:
            return ClassificationResult("Uncategorized", 0.0, [])
        probabilities = self._softmax([score * 8 for _, score in raw])
        ranked = [(name, round(probability, 3)) for (name, _), probability in zip(raw, probabilities)]
        top_name, top_probability = ranked[0]
        # Lexical prototypes are deliberately conservative so an uncertain route stays global.
        evidence_strength = min(1.0, raw[0][1] * 2.4)
        confidence = round(min(0.99, 0.55 * top_probability + 0.45 * evidence_strength), 3)
        return ClassificationResult(top_name, confidence, ranked[:3])

    @staticmethod
    def _cosine(left: Counter[str], right: Counter[str]) -> float:
        common = set(left) & set(right)
        numerator = sum(left[token] * right[token] for token in common)
        denominator = math.sqrt(sum(value * value for value in left.values())) * math.sqrt(sum(value * value for value in right.values()))
        return numerator / denominator if denominator else 0.0

    @staticmethod
    def _softmax(scores: list[float]) -> list[float]:
        maximum = max(scores)
        exponents = [math.exp(score - maximum) for score in scores]
        total = sum(exponents)
        return [value / total for value in exponents]
