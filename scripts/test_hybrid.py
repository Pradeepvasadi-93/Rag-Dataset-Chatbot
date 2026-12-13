
from app.services.retrieval.hybrid_retriever import hybrid_retrieve


query = "Does the institution help students find jobs?"

response = hybrid_retrieve(
    query=query,
    vector_top_k=20,
    bm25_top_k=20,
    fusion_top_k=10,
    final_top_k=5,
)

print("\nHYBRID RETRIEVAL RESULTS")
print("=" * 70)

print("Query:", response["query"])
print("Provider:", response["provider"])
print("Vector candidates:", response["vector_count"])
print("BM25 candidates:", response["bm25_count"])
print("Fused candidates:", response["fused_count"])

for index, result in enumerate(response["results"], start=1):

    print("\nRank:", index)
    print("FAQ ID:", result["metadata"].get("faq_id"))
    print("RRF Score:", result.get("rrf_score"))
    print("Rerank Score:", result.get("rerank_score"))
    print("Content:")
    print(result["content"])
