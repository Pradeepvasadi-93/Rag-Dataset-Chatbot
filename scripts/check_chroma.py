
from app.services.retrieval.chroma import get_collection

collection = get_collection()

print("Total documents:", collection.count())

results = collection.peek(limit=10)

print("\nStored documents:")

for index, (doc, metadata) in enumerate(
    zip(results["documents"], results["metadatas"]),
    start=1
):
    print(f"\nDocument {index}")
    print("Source:", metadata.get("source"))
    print("Category:", metadata.get("category"))
    print("Content:", doc[:250])
