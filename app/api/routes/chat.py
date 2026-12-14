
import logfire

from fastapi import APIRouter, HTTPException

from app.schemas.chat import ChatRequest, ChatResponse
from app.agents.graph import agent_graph


router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)


@router.post("/", response_model=ChatResponse)
def chat(request: ChatRequest):

    try:
        result = agent_graph.invoke({
            "current_query": request.query,
            "messages": [],
        },
        config={
            "configurable": {
                "thread_id": "mvgr_default"
            }
        })

        return ChatResponse(
            answer=result.get("answer", ""),
            sources=result.get("sources", []),
            status=result.get("status", "success"),
            model=result.get("model"),
            provider=result.get("provider"),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:
        logfire.exception(
            "Chat API request failed",
            error=str(error),
        )

        raise HTTPException(
            status_code=500,
            detail="Internal server error.",
        )
