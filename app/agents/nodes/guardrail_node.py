
import logfire

from app.agents.state import AgentState
from app.guardrails.nemo_guard import guard


def input_guardrail_node(state: AgentState) -> dict:

    query = state.get("current_query", "").strip()

    if not query:
        return {
            "answer": "Please enter a question.",
            "status": "invalid_input",
        }

    activated, response = guard(query)

    if activated:
        logfire.info("Input guardrail activated")

        return {
            "answer": response,
            "status": "guardrail_blocked",
        }

    logfire.info("Input guardrail passed")

    return {
        "status": "input_valid",
    }
