import os
from dotenv import load_dotenv
load_dotenv()

class Settings:
    LOGFIRE_TOKEN = os.getenv('LOGFIRE_TOKEN')
    GEMINI_API_KEY=os.getenv("GEMINI_API_KEY")
    GROQ_API_KEY=os.getenv("GROQ_API_KEY")
    GROQ_MODEL:str="openai/gpt-oss-120b"
    GROQ_FALLBACK_MODEL="openai/gpt-oss-20b"
    CHROMA_DB_DIR = "data"

    # Embedding providers
    PRIMARY_EMBEDDING_PROVIDER = "gemini"
    FALLBACK_EMBEDDING_PROVIDER = "sentence-transformers"

    # Gemini configuration
    GEMINI_EMBEDDING_MODEL = "models/gemini-embedding-2-preview"
    GEMINI_EMBEDDING_DIM = 3072
    GEMINI_COLLECTION = "college_documents_gemini"

    # Sentence Transformers configuration
    FALLBACK_EMBEDDING_MODEL = "all-mpnet-base-v2"
    FALLBACK_EMBEDDING_DIM = 768
    FALLBACK_COLLECTION = "college_documents_st"


settings = Settings()