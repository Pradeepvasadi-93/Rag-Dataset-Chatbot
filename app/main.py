
import logfire

from fastapi import FastAPI

from app.config import settings
from app.api.routes.chat import router as chat_router
from fastapi.middleware.cors import CORSMiddleware


if settings.LOGFIRE_TOKEN:
    logfire.configure(token=settings.LOGFIRE_TOKEN)


app = FastAPI(
    title="MVGR College AI Chatbot",
    description="An AI-powered college information assistant using RAG and LangGraph.",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(chat_router)


@app.get("/")
def greet():
    logfire.info("MVGR College AI Chatbot server started")
    return {
        "message": "Welcome to the MVGR College AI Chatbot!",
        "status": "running",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
    }
