
from pydantic import BaseModel, Field
from typing import Optional


class ChatRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="User's question about MVGR College",
    )


class SourceResponse(BaseModel):
    source_number: int
    faq_id: Optional[str] = None
    source: Optional[str] = None
    source_url: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    status: str
    sources: list[SourceResponse] = Field(default_factory=list)
    model: Optional[str] = None
    provider: Optional[str] = None
