from __future__ import annotations

import json
import math
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.db.repository import Repository  # noqa: E402
from app.services.chunking import PageText, structure_aware_chunks  # noqa: E402
from app.services.classification import PrototypeClassifier  # noqa: E402
from app.services.embeddings import HashingEmbedder  # noqa: E402
from app.services.retrieval import classifier_aware_search  # noqa: E402


def macro_f1(expected: list[str], predicted: list[str]) -> float:
    labels = sorted(set(expected) | set(predicted))
    scores: list[float] = []
    for label in labels:
        true_positive = sum(gold == label and guess == label for gold, guess in zip(expected, predicted))
        false_positive = sum(gold != label and guess == label for gold, guess in zip(expected, predicted))
        false_negative = sum(gold == label and guess != label for gold, guess in zip(expected, predicted))
        precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0
        recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0
        scores.append(2 * precision * recall / (precision + recall) if precision + recall else 0)
    return sum(scores) / len(scores) if scores else 0


def main() -> None:
    dataset_path = Path(__file__).parent / "datasets" / "questions.json"
    dataset = json.loads(dataset_path.read_text())
    classifier = PrototypeClassifier()
    embedder = HashingEmbedder()

    with tempfile.TemporaryDirectory(prefix="teir-eval-") as directory:
        repository = Repository(Path(directory) / "evaluation.db")
        repository.initialize()
        document_ids: dict[str, str] = {}
        for case in dataset:
            chunks = structure_aware_chunks([PageText(case["document_text"], 1)], case["document_title"], target_tokens=120)
            document = repository.create_document(
                "evaluation-user", case["document_title"], "PDF", len(case["document_text"]), chunks,
                category=case["category"], classification_confidence=.9, language="English",
                embeddings=embedder.encode([chunk.contextual_content for chunk in chunks]),
            )
            document_ids[case["id"]] = document.id

        expected_categories: list[str] = []
        predicted_categories: list[str] = []
        results: list[dict[str, object]] = []
        reciprocal_ranks: list[float] = []
        ndcg_scores: list[float] = []
        hits_at_five = 0
        category_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"cases": 0, "classification_correct": 0, "retrieval_hit": 0})

        for case in dataset:
            prediction = classifier.predict(case["query"])
            retrieval = classifier_aware_search(repository, embedder, classifier, "evaluation-user", case["query"], final_limit=10)
            relevant_document = document_ids[case["id"]]
            chunks = repository.all_chunks("evaluation-user")
            chunk_to_document = {str(chunk["id"]): str(chunk["document_id"]) for chunk in chunks}
            rank = next((index for index, evidence in enumerate(retrieval.evidence, 1) if chunk_to_document.get(evidence.id) == relevant_document), None)
            hit = rank is not None and rank <= 5
            hits_at_five += int(hit)
            reciprocal_ranks.append(1 / rank if rank else 0)
            ndcg_scores.append(1 / math.log2(rank + 1) if rank else 0)
            expected_categories.append(case["category"])
            predicted_categories.append(prediction.category)
            category_counts[case["category"]]["cases"] += 1
            category_counts[case["category"]]["classification_correct"] += int(prediction.category == case["category"])
            category_counts[case["category"]]["retrieval_hit"] += int(hit)
            results.append({
                "id": case["id"],
                "expected_category": case["category"],
                "predicted_category": prediction.category,
                "classification_confidence": prediction.confidence,
                "route_strategy": retrieval.route.strategy,
                "relevant_rank": rank,
                "hit_at_5": hit,
            })

    case_count = len(dataset)
    accuracy = sum(gold == guess for gold, guess in zip(expected_categories, predicted_categories)) / case_count
    report = {
        "dataset": str(dataset_path.relative_to(ROOT)),
        "cases": case_count,
        "classification": {"accuracy": round(accuracy, 4), "macro_f1": round(macro_f1(expected_categories, predicted_categories), 4)},
        "retrieval": {
            "recall_at_5": round(hits_at_five / case_count, 4),
            "mrr": round(sum(reciprocal_ranks) / case_count, 4),
            "ndcg_at_10": round(sum(ndcg_scores) / case_count, 4),
        },
        "category_counts": dict(category_counts),
        "results": results,
        "note": "Measured on the committed synthetic smoke-test corpus; replace with a manually labeled real-corpus benchmark for the report.",
    }
    output = Path(__file__).parent / "results" / "latest.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Classification accuracy: {accuracy:.1%}")
    print(f"Macro-F1: {report['classification']['macro_f1']:.3f}")
    print(f"Recall@5: {report['retrieval']['recall_at_5']:.3f}")
    print(f"MRR: {report['retrieval']['mrr']:.3f}")
    print(f"nDCG@10: {report['retrieval']['ndcg_at_10']:.3f}")
    print(f"Report: {output}")


if __name__ == "__main__":
    main()
