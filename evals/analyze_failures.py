
import json

REPORT_PATH = "evals/reports/retrieval_evaluation.json"

with open(REPORT_PATH, "r", encoding="utf-8") as file:
    report = json.load(file)

strategies = [
    "vector_only",
    "bm25_only",
    "hybrid_rrf",
    "hybrid_flashrank",
]

for strategy in strategies:
    print(f"\n{'=' * 65}")
    print(f"FAILURES: {strategy.upper()}")
    print("=" * 65)

    failures = []

    for item in report["details"]:
        result = item["strategies"][strategy]

        if result["metrics"]["hit_rate_at_5"] == 0:
            failures.append(item)

    print(f"Failed queries: {len(failures)}")

    for item in failures:
        result = item["strategies"][strategy]

        print(f"\nQuery: {item['query']}")
        print(f"Expected: {item['expected_faq_id']}")
        print(f"Retrieved: {result['retrieved_faq_ids']}")
