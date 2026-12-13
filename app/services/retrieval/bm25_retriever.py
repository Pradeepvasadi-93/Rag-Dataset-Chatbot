
import re
from rank_bm25 import BM25Okapi

from app.services.retrieval.chroma import get_collection

STOPWORDS = {
    "the", "is", "are", "a", "an", "and",
    "or", "of", "to", "in", "on", "for",
    "does", "do", "can", "could", "would",
    "how", "what", "where", "when", "why",
    "i", "we", "you", "they", "it",
    "this", "that", "these", "those",
    "my", "their", "your", "our",
    "help", "find"
}

SYNONYMS = {
    "job": ["jobs", "placement", "placements", "recruitment"],
    "jobs": ["job", "placement", "placements", "recruitment"],
    "placement": ["placements", "job", "jobs", "recruitment"],
    "placements": ["placement", "job", "jobs", "recruitment"],
    "employment": ["jobs", "placements", "recruitment"],
    "recruitment": ["jobs", "placements", "employment"],
}

def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"\b[a-z0-9]+\b", text.lower())

    expanded_tokens = []

    for token in tokens:
        if token in STOPWORDS:
            continue

        expanded_tokens.append(token)
        expanded_tokens.extend(SYNONYMS.get(token, []))

    return expanded_tokens

def retrieve_bm25(
    query: str,
    provider: str = "sentence-transformers",
    top_k: int = 20,
) -> list[dict]:
    """
    Retrieve documents using BM25 keyword matching.

    Uses documents stored in the provider's ChromaDB collection.
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    # 1. Load documents from the selected collection.
    collection = get_collection(provider)

    stored_data = collection.get(
        include=["documents", "metadatas"]
    )

    ids = stored_data.get("ids", [])
    documents = stored_data.get("documents", [])
    metadatas = stored_data.get("metadatas", [])

    if not documents:
        return []

    # 2. Tokenize the document corpus.
    tokenized_corpus = [
        tokenize(document or "")
        for document in documents
    ]

    # Ignore empty documents when constructing the index.
    valid_indices = [
        i for i, tokens in enumerate(tokenized_corpus)
        if tokens
    ]

    if not valid_indices:
        return []

    corpus = [
        tokenized_corpus[i]
        for i in valid_indices
    ]

    # 3. Build BM25 index.
    bm25 = BM25Okapi(corpus)

    # 4. Search using query tokens.
    query_tokens = tokenize(query)

    if not query_tokens:
        return []

    scores = bm25.get_scores(query_tokens)

    # 5. Rank documents by BM25 score.
    ranked_indices = sorted(
        range(len(scores)),
        key=lambda i: scores[i],
        reverse=True,
    )

    results = []

    for index in ranked_indices[:top_k]:

        if scores[index] <= 0:
            continue

        original_index = valid_indices[index]

        results.append({
            "id": ids[original_index],
            "content": documents[original_index],
            "metadata": metadatas[original_index] or {},
            "bm25_score": float(scores[index]),
            "rank": len(results) + 1,
        })

    return results
