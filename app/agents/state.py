
from typing import Annotated, Optional, Literal
from typing_extensions import TypedDict

from langgraph.graph.message import add_messages


class AgentState(TypedDict, total=False):

    # Conversation history
    messages: Annotated[list, add_messages]

    # Current user input
    current_query: str

    # Query after understanding conversation context
    rewritten_query: str

    # Planner decision
    intent: Literal[
        "CONVERSATIONAL",
        "COLLEGE_QUERY",
        "OUT_OF_SCOPE",
    ]

    # Retrieval information
    retrieved_documents: list[dict]
    context: str
    sources: list[dict]

    # Evidence validation
    evidence_sufficient: bool

    # Generated response
    answer: str

    # Response status
    status: str

    # Model and retrieval metadata
    model: Optional[str]
    provider: Optional[str]
