
import os
import yaml

from nemoguardrails import RailsConfig

from app.config import settings
from app.guardrails.colang_rules import COLANG_CONTENT


def build_rails_config() -> RailsConfig:

    if not settings.GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is not configured.")

    if not settings.GROQ_MODEL:
        raise ValueError("GROQ_MODEL is not configured.")

    os.environ["GROQ_API_KEY"] = settings.GROQ_API_KEY

    config_data = {
        "models": [
            {
                "type": "main",
                "engine": "openai",
                "model": settings.GROQ_MODEL,
                "api_key_env_var": "GROQ_API_KEY",
                "parameters": {
                    "base_url": "https://api.groq.com/openai/v1",
                    "temperature": 0.1,
                },
            }
        ],
        "instructions": [
            {
                "type": "general",
                "content": (
                    "You are the MVGR College AI assistant. "
                    "Help users with college-related information. "
                    "Do not invent college facts."
                ),
            }
        ],
    }

    yaml_content = yaml.safe_dump(
        config_data,
        sort_keys=False,
    )

    return RailsConfig.from_content(
        colang_content=COLANG_CONTENT,
        yaml_content=yaml_content,
    )
