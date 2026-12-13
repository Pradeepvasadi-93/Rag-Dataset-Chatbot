
import json
from pathlib import Path


def parse_json(file_path: str) -> list[dict]:
    """
    Parse MVGR FAQ JSON data.

    Supports:
    1. Root-level category list
    2. Single category object
    3. Legacy root-level FAQs object

    Returns documents containing page_content and metadata.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {path}")

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    # Normalize root structure
    if isinstance(data, list):
        categories = data

    elif isinstance(data, dict):
        if "faqs" in data:
            categories = [data]
        else:
            raise ValueError("Invalid FAQ JSON structure")

    else:
        raise ValueError("JSON root must be a list or dictionary")

    documents = []

    for category_data in categories:

        if not isinstance(category_data, dict):
            continue

        category = category_data.get("category", "general")
        faqs = category_data.get("faqs", [])

        if not isinstance(faqs, list):
            continue

        for faq in faqs:

            if not isinstance(faq, dict):
                continue

            question = faq.get("question", "")
            answer = faq.get("answer", "")

            if not isinstance(question, str) or not isinstance(answer, str):
                continue

            question = question.strip()
            answer = answer.strip()

            if not question or not answer:
                continue

            alternate_questions = faq.get("alternate_questions", [])
            keywords = faq.get("keywords", [])

            if not isinstance(alternate_questions, list):
                alternate_questions = []

            if not isinstance(keywords, list):
                keywords = []

            # Build searchable content
            content = f"""
Question: {question}

Alternate Questions:
{chr(10).join(alternate_questions)}

Keywords: {", ".join(keywords)}

Answer: {answer}
""".strip()

            faq_metadata = faq.get("metadata", {})

            if not isinstance(faq_metadata, dict):
                faq_metadata = {}

            metadata = {
                "source": faq_metadata.get("source", path.name),
                "faq_id": faq.get("id", ""),
                "category": category,
                "source_type": faq_metadata.get("source_type", "unknown"),
                "confidence": faq_metadata.get("confidence", "unknown"),
                "doc_type": "faq"
            }

            source_url = faq_metadata.get("source_url")

            if source_url:
                metadata["source_url"] = source_url

            last_verified = faq_metadata.get("last_verified")

            if last_verified:
                metadata["last_verified"] = last_verified

            documents.append({
                "page_content": content,
                "metadata": metadata
            })

    return documents
