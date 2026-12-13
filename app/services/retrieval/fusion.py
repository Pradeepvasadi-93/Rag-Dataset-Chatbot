
def reciprocal_rank_fusion(
    result_lists: list[list[dict]],
    top_k: int = 10,
    k: int = 60,
) -> list[dict]:
    """
    Combine multiple ranked result lists using
    Reciprocal Rank Fusion (RRF).

    Documents are identified using their ChromaDB IDs.
    """

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    if k < 1:
        raise ValueError("RRF k must be at least 1.")

    fused_results = {}

    for results in result_lists:

        for rank, result in enumerate(results, start=1):

            document_id = result.get("id")

            if document_id is None:
                raise ValueError(
                    "Every retrieval result must contain an ID."
                )

            if document_id not in fused_results:
                fused_results[document_id] = {
                    **result,
                    "rrf_score": 0.0,
                    "retrieval_ranks": [],
                }

            fused_results[document_id]["rrf_score"] += (
                1.0 / (k + rank)
            )

            fused_results[document_id]["retrieval_ranks"].append(rank)

    ranked_results = sorted(
        fused_results.values(),
        key=lambda item: item["rrf_score"],
        reverse=True,
    )

    return ranked_results[:top_k]
