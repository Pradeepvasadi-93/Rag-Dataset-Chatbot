
import json
from datetime import datetime
from pathlib import Path

from app.services.retrieval.retriever import retrieve
from app.services.retrieval.bm25_retriever import retrieve_bm25
from app.services.retrieval.fusion import reciprocal_rank_fusion
from app.services.retrieval.reranker import rerank_documents

# --------------------------------------------------
# Configuration
# --------------------------------------------------

DATASET_PATH = Path("evals/datasets/retrieval_eval.json")
RESULTS_DIR = Path("evals/results")
REPORTS_DIR = Path("evals/reports")

VECTOR_TOP_K = 20
BM25_TOP_K = 20
FUSION_TOP_K = 10
FINAL_TOP_K = 5

# --------------------------------------------------
# Helpers
# --------------------------------------------------

def normalize_faq_id(faq_id):
    """Normalize IDs so ADM_001 and adm_001 match."""
    if faq_id is None:
        return None

    return str(faq_id).strip().upper()

def extract_faq_ids(results):
    """
    Extract unique FAQ IDs while preserving retrieval order.

    Multiple chunks belonging to the same FAQ should
    count as one retrieved FAQ.
    """
    faq_ids = []
    seen = set()
    for result in results:
        metadata = result.get("metadata") or {}
        faq_id = metadata.get("faq_id")

        normalized_id = normalize_faq_id(faq_id)

        if normalized_id and normalized_id not in seen:
            faq_ids.append(normalized_id)
            seen.add(normalized_id)
    return faq_ids

# --------------------------------------------------
# Metrics
# --------------------------------------------------

def calculate_metrics(retrieved_ids, expected_ids):
    retrieved_ids = retrieved_ids[:FINAL_TOP_K]
    expected_ids = {
        normalize_faq_id(faq_id)
        for faq_id in expected_ids
        if faq_id
    }

    retrieved_set = set(retrieved_ids)
    relevant_found = len(retrieved_set & expected_ids)
    recall = (
        relevant_found / len(expected_ids)
        if expected_ids else 0.0
    )

    reciprocal_rank = 0.0

    for rank, faq_id in enumerate(retrieved_ids, start=1):
        if faq_id in expected_ids:
            reciprocal_rank = 1.0 / rank
            break

    hit_rate = 1.0 if relevant_found > 0 else 0.0

    return {
        "recall_at_5": recall,
        "mrr_at_5": reciprocal_rank,
        "hit_rate_at_5": hit_rate,
    }

# --------------------------------------------------
# Dataset
# --------------------------------------------------

def load_dataset():
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list):
        raise ValueError("Evaluation dataset must be a JSON list.")

    for index, item in enumerate(dataset, start=1):
        if not item.get("query") or not item.get("expected_faq_id"):
            raise ValueError(f"Invalid evaluation entry at index {index}")

    return dataset

# --------------------------------------------------
# Evaluation
# --------------------------------------------------

def evaluate():
    dataset = load_dataset()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    strategies = {
        "vector_only": [],
        "bm25_only": [],
        "hybrid_rrf": [],
        "hybrid_flashrank": [],
    }

    detailed_results = []

    print("\nRETRIEVAL EVALUATION STARTED")
    print("=" * 60)
    print(f"Total queries: {len(dataset)}")

    for index, item in enumerate(dataset, start=1):

        query = item["query"]
        expected_id = item["expected_faq_id"]

        print(f"\n[{index}/{len(dataset)}] {query}")

        # ------------------------------------------
        # 1. Vector retrieval
        # ------------------------------------------

        vector_response = retrieve(
            query=query,
            top_k=VECTOR_TOP_K
        )

        provider = vector_response["provider"]
        vector_results = vector_response["results"]

        vector_top = vector_results[:FINAL_TOP_K]

        # ------------------------------------------
        # 2. BM25 retrieval
        # ------------------------------------------

        bm25_results = retrieve_bm25(
            query=query,
            provider=provider,
            top_k=BM25_TOP_K
        )

        bm25_top = bm25_results[:FINAL_TOP_K]

        # ------------------------------------------
        # 3. Hybrid RRF
        # ------------------------------------------

        fused_results = reciprocal_rank_fusion(
            [vector_results, bm25_results],
            top_k=FUSION_TOP_K
        )

        rrf_top = fused_results[:FINAL_TOP_K]

        # ------------------------------------------
        # 4. Hybrid + FlashRank
        # ------------------------------------------

        reranked_results = rerank_documents(
            query=query,
            documents=fused_results,
            top_n=FINAL_TOP_K
        )

        # ------------------------------------------
        # Extract unique FAQ IDs
        # ------------------------------------------

        strategy_results = {
            "vector_only": vector_top,
            "bm25_only": bm25_top,
            "hybrid_rrf": rrf_top,
            "hybrid_flashrank": reranked_results,
        }

        query_result = {
            "query": query,
            "expected_faq_id": expected_id,
            "provider": provider,
            "strategies": {},
        }

        for strategy_name, results in strategy_results.items():

            retrieved_ids = extract_faq_ids(results)

            metrics = calculate_metrics(
                retrieved_ids,
                [expected_id]
            )

            strategies[strategy_name].append(metrics)

            query_result["strategies"][strategy_name] = {
                "retrieved_faq_ids": retrieved_ids,
                "metrics": metrics,
            }

        detailed_results.append(query_result)

    # --------------------------------------------------
    # Aggregate metrics
    # --------------------------------------------------

    summary = {}

    for strategy_name, query_metrics in strategies.items():

        total = len(query_metrics)

        summary[strategy_name] = {
            metric: (
                sum(item[metric] for item in query_metrics) / total
                if total else 0.0
            )
            for metric in [
                "recall_at_5",
                "mrr_at_5",
                "hit_rate_at_5",
            ]
        }

    # --------------------------------------------------
    # Save reports
    # --------------------------------------------------

    timestamp = datetime.now().isoformat(timespec="seconds")

    report = {
        "timestamp": timestamp,
        "total_queries": len(dataset),
        "top_k": FINAL_TOP_K,
        "summary": summary,
        "details": detailed_results,
    }

    report_path = REPORTS_DIR / "retrieval_evaluation.json"

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print("\n\nEVALUATION SUMMARY")
    print("=" * 75)

    print(
        f"{'Strategy':<22}"
        f"{'Recall@5':>12}"
        f"{'MRR@5':>12}"
        f"{'Hit Rate@5':>15}"
    )

    print("-" * 75)

    for strategy_name, metrics in summary.items():

        print(
            f"{strategy_name:<22}"
            f"{metrics['recall_at_5']:>12.4f}"
            f"{metrics['mrr_at_5']:>12.4f}"
            f"{metrics['hit_rate_at_5']:>15.4f}"
        )

    print("-" * 75)
    print(f"\nReport saved to: {report_path}")


if __name__ == "__main__":
    evaluate()
