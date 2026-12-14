
import logfire

from app.services.retrieval.hybrid_retriever import hybrid_retrieve
from app.services.generation.context_builder import build_context
from app.services.generation.generation import generate_answer


def answer_query(query: str) -> dict:

    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    try:
        # Step 1: Retrieve relevant documents
        retrieval_result = hybrid_retrieve(
            query=query,
            vector_top_k=20,
            bm25_top_k=20,
            fusion_top_k=10,
            final_top_k=5,
        )

        documents = retrieval_result.get("results", [])

        if not documents:
            return {
                "answer": (
                    "I don't have enough verified information "
                    "to answer this question."
                ),
                "status": "insufficient_context",
                "sources": [],
            }

        # Step 2: Build context from retrieved documents
        context, sources = build_context(
            retrieved_documents=documents,
            max_documents=5,
        )

        if not context:
            return {
                "answer": (
                    "I don't have enough verified information "
                    "to answer this question."
                ),
                "status": "insufficient_context",
                "sources": [],
            }

        # Step 3: Generate answer using Groq
        generation_result = generate_answer(
            query=query,
            context=context,
        )

        # Step 4: Return answer with source information
        return {
            "answer": generation_result["answer"],
            "status": generation_result["status"],
            "sources": sources,
            "model": generation_result.get("model"),
            "provider": retrieval_result.get("provider"),
        }

    except Exception as error:

        logfire.exception(
            "RAG pipeline failed",
            error=str(error),
        )

        return {
            "answer": (
                "Something went wrong while processing your question. "
                "Please try again."
            ),
            "status": "pipeline_error",
            "sources": [],
        }
