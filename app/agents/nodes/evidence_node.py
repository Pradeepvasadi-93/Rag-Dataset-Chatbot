
import logfire

from app.agents.state import AgentState


def evidence_node(state: AgentState) -> dict:

    context = state.get("context", "").strip()
    documents = state.get("retrieved_documents", [])
    sources = state.get("sources", [])

    # 1. Check whether retrieval returned evidence
    if not context or not documents:

        logfire.info(
            "Evidence validation failed",
            reason="No retrieved evidence",
        )

        return {
            "evidence_sufficient": False,
            "status": "insufficient_context",
        }

    # 2. Check whether sources are available
    if not sources:

        logfire.info(
            "Evidence validation failed",
            reason="No source references",
        )

        return {
            "evidence_sufficient": False,
            "status": "insufficient_sources",
        }

    # 3. Evidence passed basic validation
    logfire.info(
        "Evidence validation passed",
        document_count=len(documents),
        source_count=len(sources),
    )

    return {
        "evidence_sufficient": True,
        "status": "evidence_verified",
    }
