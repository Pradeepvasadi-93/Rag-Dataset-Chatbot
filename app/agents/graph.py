
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from app.agents.state import AgentState

from app.agents.nodes.guardrail_node import input_guardrail_node
from app.agents.nodes.planner_node import planner_node
from app.agents.nodes.retriever_node import retrieve_node
from app.agents.nodes.evidence_node import evidence_node
from app.agents.nodes.responder_node import generate_node


def route_after_guardrail(state: AgentState) -> str:

    if state.get("status") in {
        "guardrail_blocked",
        "invalid_input",
    }:
        return "end"

    return "planner"


def route_after_planner(state: AgentState) -> str:

    intent = state.get("intent")

    if intent == "COLLEGE_QUERY":
        return "retrieve"

    return "generate"


def build_graph():

    workflow = StateGraph(AgentState)

    workflow.add_node("input_guardrail", input_guardrail_node)
    workflow.add_node("planner", planner_node)
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("evidence", evidence_node)
    workflow.add_node("generate", generate_node)

    workflow.add_edge(START, "input_guardrail")

    workflow.add_conditional_edges(
        "input_guardrail",
        route_after_guardrail,
        {
            "end": END,
            "planner": "planner",
        },
    )

    workflow.add_conditional_edges(
        "planner",
        route_after_planner,
        {
            "retrieve": "retrieve",
            "generate": "generate",
        },
    )

    workflow.add_edge("retrieve", "evidence")
    workflow.add_edge("evidence", "generate")
    workflow.add_edge("generate", END)

    # Create in-memory conversation checkpointing
    checkpointer = MemorySaver()

    return workflow.compile(checkpointer=checkpointer)


agent_graph = build_graph()
