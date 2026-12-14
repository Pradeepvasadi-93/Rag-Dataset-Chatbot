
from typing import Literal

from pydantic import BaseModel, Field
from langchain_groq import ChatGroq

from app.config import settings
from app.agents.state import AgentState


class PlannerDecision(BaseModel):

    intent: Literal[
        "CONVERSATIONAL",
        "COLLEGE_QUERY",
        "OUT_OF_SCOPE",
    ] = Field(
        description="The user's query category."
    )

    rewritten_query: str = Field(
        description="A standalone, context-aware version of the user's question."
    )


_planner_model = None


def get_planner_model():

    global _planner_model

    if _planner_model is None:

        model = ChatGroq(
            model=settings.GROQ_MODEL,
            groq_api_key=settings.GROQ_API_KEY,
            temperature=0,
            max_retries=2,
        )

        _planner_model = model.with_structured_output(
            PlannerDecision
        )

    return _planner_model


def planner_node(state: AgentState) -> dict:

    query = state.get("current_query", "").strip()

    if not query:
        return {
            "intent": "OUT_OF_SCOPE",
            "rewritten_query": "",
        }

    history = state.get("messages", [])

    history_text = "\n".join(
        f"{message.type}: {message.content}"
        for message in history[-6:]
        if hasattr(message, "content")
    )

    prompt = f"""
You are the query planner for the MVGR College AI assistant.

Your job is to classify the user's latest message and rewrite
follow-up questions into standalone questions.

INTENT RULES:

1. CONVERSATIONAL:
   Greetings, thanks, acknowledgements and casual conversation
   that do not require college information.

2. COLLEGE_QUERY:
   Questions about MVGR College, admissions, fees, courses,
   placements, facilities, academics and student life.

3. OUT_OF_SCOPE:
   Questions unrelated to MVGR College that are not simple
   conversational messages.

REWRITING RULES:

- Use conversation history to understand follow-up questions.
- Preserve the user's actual intent.
- Do not invent facts.
- Do not answer the question.
- For standalone questions, preserve their meaning.
- For conversational messages, keep the rewritten query simple.

CONVERSATION HISTORY:
{history_text}

LATEST USER MESSAGE:
{query}
"""

    decision = get_planner_model().invoke(prompt)

    return {
        "intent": decision.intent,
        "rewritten_query": decision.rewritten_query,
    }
