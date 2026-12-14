
import time
import logfire

from langchain_groq import ChatGroq

from app.config import settings
from app.services.generation.prompt import (
    SYSTEM_PROMPT,
    build_user_prompt,
)


_models = {}


def get_model(model_name: str):

    if model_name not in _models:

        _models[model_name] = ChatGroq(
            model=model_name,
            groq_api_key=settings.GROQ_API_KEY,
            temperature=0.2,
            max_retries=0,
        )

    return _models[model_name]


def is_rate_limit_error(error: Exception) -> bool:
    """Identify Groq rate-limit errors."""

    status_code = getattr(error, "status_code", None)

    response = getattr(error, "response", None)

    if status_code == 429:
        return True

    if response is not None:
        if getattr(response, "status_code", None) == 429:
            return True

    error_message = str(error).lower()

    rate_limit_indicators = [
        "429",
        "rate limit",
        "rate_limit_exceeded",
        "too many requests",
        "tokens per minute",
        "requests per minute",
        "resource exhausted",
    ]

    return any(
        indicator in error_message
        for indicator in rate_limit_indicators
    )


def generate_answer(query: str, context: str) -> dict:

    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    if not context or not context.strip():
        return {
            "answer": (
                "I don't have enough verified information "
                "to answer this question."
            ),
            "status": "insufficient_context",
        }

    primary_model = settings.GROQ_MODEL
    fallback_model = settings.GROQ_FALLBACK_MODEL

    models_to_try = [primary_model]

    if fallback_model and fallback_model != primary_model:
        models_to_try.append(fallback_model)

    user_prompt = build_user_prompt(
        query=query,
        context=context,
    )

    start_time = time.time()

    for index, model_name in enumerate(models_to_try):

        try:

            model = get_model(model_name)

            response = model.invoke([
                ("system", SYSTEM_PROMPT),
                ("human", user_prompt),
            ])

            answer = response.content

            if not isinstance(answer, str) or not answer.strip():
                raise ValueError(
                    f"{model_name} returned an empty or invalid response"
                )

            duration = round(time.time() - start_time, 3)

            logfire.info(
                "Answer generated successfully",
                model=model_name,
                duration=duration,
            )

            return {
                "answer": answer.strip(),
                "status": "success",
                "model": model_name,
                "generation_time": duration,
            }

        except Exception as error:

            if is_rate_limit_error(error) and index < len(models_to_try) - 1:

                logfire.warning(
                    "Groq rate limit reached. Switching to fallback model.",
                    failed_model=model_name,
                    fallback_model=models_to_try[index + 1],
                )

                continue

            logfire.exception(
                "Answer generation failed",
                model=model_name,
                error=str(error),
            )

            return {
                "answer": (
                    "I'm unable to generate an answer right now. "
                    "Please try again later."
                ),
                "status": "generation_error",
                "model": model_name,
            }

    return {
        "answer": (
            "I'm unable to generate an answer right now. "
            "Please try again later."
        ),
        "status": "generation_error",
    }
