
from app.services.retrieval.embedding_registry import (
    get_all_providers,
    get_provider_info,
    is_collection_ready
)


def main():

    print("\nEMBEDDING REGISTRY")
    print("=" * 50)

    providers = get_all_providers()

    for provider in providers:

        print(f"\nProvider: {provider['provider']}")
        print(f"Model: {provider['model_name']}")
        print(f"Dimensions: {provider['dimension']}")
        print(f"Collection: {provider['collection_name']}")
        print(f"Status: {provider['status']}")
        print(f"Documents: {provider['document_count']}")

        print(
            "Ready for retrieval:",
            is_collection_ready(provider["provider"])
        )

    print("\nGemini details:")
    print(get_provider_info("gemini"))


if __name__ == "__main__":
    main()
