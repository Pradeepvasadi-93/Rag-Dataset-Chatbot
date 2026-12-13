
import logfire

from app.services.retrieval.retriever import retrieve
from app.services.retrieval.bm25_retriever import retrieve_bm25
from app.services.retrieval.fusion import reciprocal_rank_fusion
from app.services.retrieval.reranker import rerank_documents


def hybrid_retrieve(
    query: str,
    vector_top_k: int = 20,
    bm25_top_k: int = 20,
    fusion_top_k: int = 10,
    final_top_k: int = 5,
) -> dict:
    """
    Hybrid retrieval pipeline:

    1. Vector retrieval
    2. BM25 retrieval
    3. RRF fusion
    4. FlashRank reranking
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    # 1. Vector retrieval
    vector_response = retrieve(
        query=query,
        top_k=vector_top_k,
    )

    provider = vector_response["provider"]
    vector_results = vector_response["results"]

    # 2. BM25 retrieval from the same provider collection
    bm25_results = retrieve_bm25(
        query=query,
        provider=provider,
        top_k=bm25_top_k,
    )

    logfire.info(
        f"Hybrid candidates: vector={len(vector_results)}, "
        f"bm25={len(bm25_results)}"
    )

    # 3. Reciprocal Rank Fusion
    fused_results = reciprocal_rank_fusion(
        result_lists=[
            vector_results,
            bm25_results,
        ],
        top_k=fusion_top_k,
    )

    # 4. FlashRank reranking
    final_results = rerank_documents(
        query=query,
        documents=fused_results,
        top_n=final_top_k,
    )

    return {
        "query": query,
        "provider": provider,
        "vector_count": len(vector_results),
        "bm25_count": len(bm25_results),
        "fused_count": len(fused_results),
        "results": final_results,
    }
