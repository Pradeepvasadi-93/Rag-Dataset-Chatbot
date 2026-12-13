
from app.services.retrieval.retriever import retrieve


def main():
    query = "Does the institution help students find jobs?"

    response = retrieve(query, top_k=5)

    print("\nRETRIEVAL RESULTS")
    print("=" * 50)

    print("Query:", response["query"])
    print("Embedding provider:", response["provider"])

    for index, result in enumerate(response["results"], start=1):
        print(f"\nResult {index}")
        print("-" * 50)

        print("Content:", result["content"])
        print("Source:", result["metadata"].get("source"))
        print("Distance:", result["distance"])
        print("Similarity:", result["similarity"])


if __name__ == "__main__":
    main()
