
from app.services.retrieval.bm25_retriever import retrieve_bm25

query = "Does the institution help students find jobs?"

results = retrieve_bm25(
    query=query,
    provider="sentence-transformers",
    top_k=5,
)

print("\nBM25 RETRIEVAL RESULTS")
print("=" * 60)

for result in results:

    print(f"\nRank: {result['rank']}")
    print(f"FAQ ID: {result['metadata'].get('faq_id')}")
    print(f"BM25 Score: {result['bm25_score']:.4f}")
    print(f"Content:\n{result['content']}")
