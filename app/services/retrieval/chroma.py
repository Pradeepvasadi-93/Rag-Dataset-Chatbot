import os
import uuid
import chromadb

from app.config import settings

# Initialize persistent ChromaDB client
client = chromadb.PersistentClient(
    path=settings.CHROMA_DB_DIR
)

COLLECTIONS = {
    "gemini": settings.GEMINI_COLLECTION,
    "sentence-transformers": settings.FALLBACK_COLLECTION,
}




def store_chunks(
    chunks: list[str],
    embeddings: list[list[float]],
    filename: str,
    source_type: str,
    chunk_metadatas: list[dict] = None,
    provider: str = "gemini"
):
    """Store chunks, embeddings and metadata in ChromaDB."""

    if not chunks:
        return 0

    if len(chunks) != len(embeddings):
        raise ValueError("Chunks and embeddings count mismatch")

    if chunk_metadatas is None:
        chunk_metadatas = [{} for _ in chunks]

    if len(chunks) != len(chunk_metadatas):
        raise ValueError("Chunks and metadata count mismatch")

    expected_dim = (
        settings.GEMINI_EMBEDDING_DIM
        if provider == "gemini"
        else settings.FALLBACK_EMBEDDING_DIM
        if provider == "sentence-transformers"
        else None
    )

    if expected_dim is None:
        raise ValueError(f"Unsupported provider: {provider}")

    for embedding in embeddings:
        if len(embedding) != expected_dim:
            raise ValueError(
                f"{provider} expects {expected_dim} dimensions, "
                f"received {len(embedding)}"
            )


    ids = []
    metadatas = []

    for index, (chunk, extra_metadata) in enumerate(
        zip(chunks, chunk_metadatas)
    ):

        unique_key = f"{filename}:{index}:{chunk}"

        chunk_id = str(
            uuid.uuid5(uuid.NAMESPACE_URL, unique_key)
        )

        ids.append(chunk_id)

        metadata = {
            "source": filename,
            "source_type": source_type,
            "chunk_index": index,
            "embedding_provider": provider,
            "embedding_dimension": expected_dim,
        }

        for key, value in extra_metadata.items():
            if isinstance(value, (str, int, float, bool)):
                metadata[key] = value

        metadatas.append(metadata)

    collection = get_collection(provider)

    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(ids)

def get_collection(provider: str = "gemini"):
    """Get the ChromaDB collection for a specific provider."""

    if provider not in COLLECTIONS:
        raise ValueError(f"Unsupported embedding provider: {provider}")

    return client.get_or_create_collection(
        name=COLLECTIONS[provider],
        metadata={"hnsw:space": "cosine"},
        embedding_function=None
    )

def reset_collection(provider: str = "gemini"):
    """Delete and recreate the collection."""

    if provider not in COLLECTIONS:
        raise ValueError(f"Unsupported provider: {provider}")

    collection_name = COLLECTIONS[provider]

    try:
        client.delete_collection(name=collection_name)
    except Exception:
        pass

    return get_collection(provider)



def get_collection_count(provider: str = "gemini"):
    return get_collection(provider).count()