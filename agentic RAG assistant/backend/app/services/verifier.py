from __future__ import annotations

import re

from app.models import Evidence, Verification


def verify_answer(answer: str, evidence: list[Evidence]) -> Verification:
    claim_sentences = [sentence for sentence in re.split(r"(?<=[.!?])\s+", answer) if len(sentence.split()) >= 5]
    citations = re.findall(r"\[(\d+)\]", answer)
    valid = [int(item) for item in citations if 0 < int(item) <= len(evidence)]
    coverage = min(1.0, len(set(valid)) / max(1, min(len(claim_sentences), len(evidence))))
    missing: list[str] = []
    if not evidence:
        missing.append("No relevant evidence was retrieved")
    supported = bool(evidence) and coverage >= 0.3 and not missing
    return Verification(supported=supported, citation_coverage=round(coverage, 2), freshness_verified=True, missing_evidence=missing, retry_required=bool(missing))
