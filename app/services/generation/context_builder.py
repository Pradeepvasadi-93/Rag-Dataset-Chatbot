
def build_context(
    retrieved_documents: list[dict],
    max_documents: int = 5,
) -> tuple[str, list[dict]]:

    if max_documents < 1:
        raise ValueError("max_documents must be at least 1")

    if not retrieved_documents:
        return "", []

    context_parts = []
    sources = []
    seen_sources = set()

    for document in retrieved_documents:

        if len(sources) >= max_documents:
            break

        content = document.get("content", "").strip()
        metadata = document.get("metadata") or {}

        if not content:
            continue

        faq_id = metadata.get("faq_id")
        source = metadata.get("source", "Unknown source")
        source_url = metadata.get("source_url")

        # Avoid including the same FAQ multiple times
        source_key = faq_id or content

        if source_key in seen_sources:
            continue

        seen_sources.add(source_key)

        source_number = len(sources) + 1

        context_parts.append(
            f"[Source {source_number}]\n"
            f"FAQ ID: {faq_id or 'Unknown'}\n"
            f"Category: {metadata.get('category', 'Unknown')}\n"
            f"Content:\n{content}"
        )

        sources.append({
            "source_number": source_number,
            "faq_id": faq_id,
            "source": source,
            "source_url": source_url,
        })

    context = "\n\n".join(context_parts)

    return context, sources
