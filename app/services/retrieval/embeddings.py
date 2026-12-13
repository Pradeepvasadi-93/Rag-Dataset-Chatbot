import time
import logfire
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from app.config import settings

BATCH_SIZE = 50

_active_models = {}

def _load_gemini():
    """Initialize Gemini embedding model."""

    if not settings.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is missing")

    return GoogleGenerativeAIEmbeddings(
        model=settings.GEMINI_EMBEDDING_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
    )


def _load_fallback():
    from sentence_transformers import SentenceTransformer
    logfire.info("Loading sentence-transformer fallback (all-mpnet-base-v2, 768-dim).")
    return SentenceTransformer("all-mpnet-base-v2")

def _is_rate_limit_error(error: Exception) -> bool:
    error_text = str(error).lower()

    return any(
        keyword in error_text
        for keyword in (
            "429",
            "rate limit",
            "quota",
            "resource_exhausted",
        )
    )

def _get_model(provider: str):
    """Load and cache the requested embedding model."""

    if provider in _active_models:
        return _active_models[provider]

    if provider == "gemini":
        model = _load_gemini()

    elif provider == "sentence-transformers":
        model = _load_fallback()

    else:
        raise ValueError(f"Unsupported provider: {provider}")

    _active_models[provider] = model

    return model

def _switch_to_fallback():
    global _active_model, _model_type

    logfire.warning(
        "Gemini rate limit reached. Switching to Sentence Transformers."
    )

    _active_model = _load_fallback()
    _model_type = "fallback"

    logfire.info(
        "Fallback active: all-mpnet-base-v2 (768 dimensions)"
    )


def get_embedding_dim(provider: str) -> int:

    if provider == "gemini":
        return settings.GEMINI_EMBEDDING_DIM

    if provider == "sentence-transformers":
        return settings.FALLBACK_EMBEDDING_DIM

    raise ValueError(f"Unsupported provider: {provider}")

def _embed_with_provider(
    texts: list[str],
    provider: str
) -> list[list[float]]:

    model = _get_model(provider)
    embeddings = []

    for i in range(0, len(texts), BATCH_SIZE):

        batch = texts[i:i + BATCH_SIZE]

        if provider == "gemini":

            for attempt in range(4):

                try:
                    result = model.embed_documents(batch)

                    if len(result) != len(batch):
                        raise ValueError("Gemini embedding count mismatch")

                    embeddings.extend(result)
                    break

                except Exception as e:

                    if _is_rate_limit_error(e) and attempt < 3:

                        wait = 2 ** attempt

                        logfire.warning(
                            f"Gemini rate limited. Retrying in {wait}s"
                        )

                        time.sleep(wait)

                    else:
                        raise

        else:

            result = model.encode(
                batch,
                show_progress_bar=False
            ).tolist()

            embeddings.extend(result)

    return embeddings


def embed_texts(
    texts: list[str],
    provider: str = "gemini"
) -> tuple[list[list[float]], str]:
    """
    Generate embeddings.

    Returns:
        embeddings, actual_provider
    """

    try:

        embeddings = _embed_with_provider(texts, provider)

        return embeddings, provider

    except Exception as e:

        if provider == "gemini" and _is_rate_limit_error(e):

            logfire.warning(
                "Gemini rate limit persisted. "
                "Switching to Sentence Transformers."
            )

            embeddings = _embed_with_provider(
                texts,
                "sentence-transformers"
            )

            return embeddings, "sentence-transformers"

        raise


def embed_query(
    query: str,
    provider: str = "gemini"
) -> tuple[list[float], str]:
    """Generate a query embedding with controlled fallback."""

    try:

        model = _get_model(provider)

        if provider == "gemini":
            embedding = model.embed_query(query)
        else:
            embedding = model.encode([query])[0].tolist()

        return embedding, provider

    except Exception as e:

        if provider == "gemini" and _is_rate_limit_error(e):

            logfire.warning(
                "Gemini query embedding rate limited. "
                "Using Sentence Transformers."
            )

            model = _get_model("sentence-transformers")

            embedding = model.encode([query])[0].tolist()

            return embedding, "sentence-transformers"

        raise