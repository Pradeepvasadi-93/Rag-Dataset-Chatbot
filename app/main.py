import os
import logfire

from .config import settings

logfire.configure(token=settings.LOGFIRE_TOKEN)

from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def greet():
    logfire.info(f"Server Running Succesfully ✅")
    return {"message" : "Hello welcome to the ChatBuddy!"}
