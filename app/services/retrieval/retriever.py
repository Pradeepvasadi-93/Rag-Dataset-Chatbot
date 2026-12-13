import logfire

from app.services.retrieval.embeddings import embed_query
from app.services.retrieval.chroma import (
    get_collection,
    get_collection_count,
)
from app.services.retrieval.embedding_registry import is_collection_ready

PROVIDER_PRIORITY = [
    "gemini",
    "sentence-transformers",
]

def select_embedding_provider():
    """
    Select an embedding provider whose ChromaDB
    collection is ready for retrieval.
    """

    for provider in PROVIDER_PRIORITY:
        if is_collection_ready(provider):
            return provider

    raise RuntimeError(
        "No embedding provider is ready for retrieval. "
        "Please run the ingestion pipeline first."
    )

def retrieve(
    query: str,
    top_k: int = 5,
) -> dict:
    """
    Retrieve relevant document chunks from ChromaDB.

    Args:
        question: Student's question.
        top_k: Maximum number of chunks to retrieve.
        min_similarity: Optional minimum cosine similarity (0 to 1).
        where: Optional ChromaDB metadata filter.

    Returns:
        List of retrieved chunks with metadata and similarity.
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    # 1. Select a ready embedding provider.
    provider = select_embedding_provider()

    # 2. Generate the query embedding.
    query_embedding, actual_provider = embed_query(
        query,
        provider=provider,
    )

    # 3. Handle a possible Gemini rate-limit fallback.
    if actual_provider != provider:
        if not is_collection_ready(actual_provider):
            raise RuntimeError(
                f"{actual_provider} is not ready for retrieval."
            )

        provider = actual_provider

    # 4. Get the matching ChromaDB collection.
    collection = get_collection(provider)

    # 5. Avoid requesting more results than available.
    document_count = get_collection_count(provider)

    if document_count == 0:
        return {
            "query": query,
            "provider": provider,
            "results": [],
        }

    result_count = min(top_k, document_count)

    # 6. Search using the query embedding.
    search_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=result_count,
        include=["documents", "metadatas", "distances"],
    )

    # 7. Format the retrieved results.
    ids = search_results.get("ids", [[]])[0]
    documents = search_results.get("documents", [[]])[0]
    metadatas = search_results.get("metadatas", [[]])[0]
    distances = search_results.get("distances", [[]])[0]

    results = []

    for document_id, document, metadata, distance in zip(
        ids,
        documents,
        metadatas,
        distances,
    ):
        results.append({
            "id": document_id,
            "content": document,
            "metadata": metadata,
            "distance": distance,
            "similarity": 1 - distance,
        })

    return {
        "query": query,
        "provider": provider,
        "results": results,
    }
