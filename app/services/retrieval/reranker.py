
import time
import logfire

from flashrank import Ranker, RerankRequest

_ranker = None


def _get_ranker() -> Ranker:
    """Initialize and cache FlashRank."""

    global _ranker

    if _ranker is None:
        logfire.info("Initializing FlashRank reranker")

        try:
            _ranker = Ranker(cache_dir="/tmp/flashrank")
        except Exception:
            logfire.warning(
                "Custom FlashRank cache failed. Using default cache."
            )
            _ranker = Ranker()

    return _ranker


def rerank_documents(
    query: str,
    documents: list[dict],
    top_n: int = 5,
) -> list[dict]:
    """
    Rerank retrieved documents using FlashRank.

    Each document must contain:
        id
        content
        metadata

    Returns:
        Original document dictionaries with rerank_score.
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_n < 1:
        raise ValueError("top_n must be at least 1.")

    if not documents:
        return []

    start_time = time.time()

    try:
        ranker = _get_ranker()

        passages = [
            {
                "id": index,
                "text": document["content"],
            }
            for index, document in enumerate(documents)
        ]

        request = RerankRequest(
            query=query,
            passages=passages,
        )

        results = ranker.rerank(request)

        reranked_documents = []

        for result in results[:top_n]:

            original_index = result["id"]

            document = documents[original_index].copy()

            document["rerank_score"] = float(result["score"])

            reranked_documents.append(document)

        duration = time.time() - start_time

        logfire.info(
            f"Reranking completed in {duration:.2f}s. "
            f"Candidates: {len(documents)}, "
            f"Returned: {len(reranked_documents)}"
        )

        return reranked_documents

    except Exception as e:

        logfire.exception(
            f"FlashRank reranking failed: {e}"
        )

        return documents[:top_n]
