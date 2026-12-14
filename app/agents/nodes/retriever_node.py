
import logfire

from app.agents.state import AgentState

from app.services.retrieval.hybrid_retriever import hybrid_retrieve
from app.services.generation.context_builder import build_context


def retrieve_node(state: AgentState) -> dict:

    query = (
        state.get("rewritten_query")
        or state.get("current_query", "")
    ).strip()

    if not query:
        return {
            "retrieved_documents": [],
            "context": "",
            "sources": [],
            "evidence_sufficient": False,
            "status": "insufficient_context",
        }

    try:

        # 1. Hybrid retrieval
        retrieval_result = hybrid_retrieve(
            query=query,
            vector_top_k=20,
            bm25_top_k=20,
            fusion_top_k=10,
            final_top_k=5,
        )

        documents = retrieval_result.get("results", [])

        # 2. Build context
        context, sources = build_context(
            retrieved_documents=documents,
            max_documents=5,
        )

        # 3. Update graph state
        logfire.info(
            "Agent retrieval completed",
            query=query,
            document_count=len(documents),
            provider=retrieval_result.get("provider"),
        )

        return {
            "retrieved_documents": documents,
            "context": context,
            "sources": sources,
            "evidence_sufficient": bool(context.strip()),
            "provider": retrieval_result.get("provider"),
            "status": (
                "retrieved"
                if context
                else "insufficient_context"
            ),
        }

    except Exception as error:

        logfire.exception(
            "Agent retrieval failed",
            error=str(error),
        )

        return {
            "retrieved_documents": [],
            "context": "",
            "sources": [],
            "evidence_sufficient": False,
            "status": "retrieval_error",
        }
