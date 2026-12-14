
import logfire

from app.agents.state import AgentState
from app.services.generation.generation import generate_answer


def generate_node(state: AgentState) -> dict:
    intent = state.get("intent", "COLLEGE_QUERY")

    query = (
        state.get("rewritten_query")
        or state.get("current_query", "")
    ).strip()

    # 1. Conversational messages
    if intent == "CONVERSATIONAL":
        return {
            "answer": (
                "Hello! I'm the MVGR College AI assistant. "
                "I can help you with admissions, courses, fees, "
                "placements, facilities and other college-related queries."
            ),
            "status": "success",
            "sources": [],
        }

    # 2. Out-of-scope messages
    if intent == "OUT_OF_SCOPE":
        return {
            "answer": (
                "I'm designed to assist with MVGR College-related "
                "queries. Please ask me something about the college."
            ),
            "status": "out_of_scope",
            "sources": [],
        }

    # 3. Validate evidence before generation
    if not state.get("evidence_sufficient", False):
        return {
            "answer": (
                "I don't have enough verified information "
                "to answer this question."
            ),
            "status": "insufficient_context",
            "sources": [],
        }

    context = state.get("context", "")

    if not context.strip():
        return {
            "answer": (
                "I don't have enough verified information "
                "to answer this question."
            ),
            "status": "insufficient_context",
            "sources": [],
        }

    # 4. Generate college-related answer
    try:
        result = generate_answer(
            query=query,
            context=context,
        )

        logfire.info(
            "Agent response generated",
            status=result.get("status"),
            model=result.get("model"),
        )

        return {
            "answer": result.get("answer", ""),
            "status": result.get("status", "generation_error"),
            "model": result.get("model"),
            "provider": state.get("provider"),
            "sources": state.get("sources", []),
        }

    except Exception as error:
        logfire.exception(
            "Agent response generation failed",
            error=str(error),
        )

        return {
            "answer": (
                "I'm unable to generate an answer right now. "
                "Please try again later."
            ),
            "status": "generation_error",
            "sources": [],
        }
