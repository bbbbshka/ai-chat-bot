"""Configuration from environment variables."""

import os
from dataclasses import dataclass, field


@dataclass
class Config:
    bot_token: str = ""
    api_key: str = ""
    api_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    admin_ids: list[int] = field(default_factory=list)
    model_name: str = "gemini-2.5-flash"
    default_daily_limit: int = 50
    max_context_messages: int = 20
    db_path: str = "data/ai_bot.db"
    system_prompt: str = (
        "Ты — полезный AI-ассистент. Отвечай кратко, по делу, на русском языке."
    )


def load_config() -> Config:
    admin_ids_raw = os.getenv("ADMIN_IDS", "")
    admin_ids: list[int] = []
    if admin_ids_raw.strip():
        for part in admin_ids_raw.split(","):
            part = part.strip()
            if part.isdigit():
                admin_ids.append(int(part))

    return Config(
        bot_token=os.getenv("BOT_TOKEN", ""),
        api_key=os.getenv("API_KEY", ""),
        api_base_url=os.getenv("API_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai"),
        admin_ids=admin_ids,
        model_name=os.getenv("MODEL_NAME", "gemini-2.5-flash"),
        default_daily_limit=int(os.getenv("DEFAULT_DAILY_LIMIT", "50")),
        max_context_messages=int(os.getenv("MAX_CONTEXT_MESSAGES", "20")),
        db_path=os.getenv("DB_PATH", "data/ai_bot.db"),
        system_prompt=os.getenv(
            "SYSTEM_PROMPT",
            "Ты — полезный AI-ассистент. Отвечай кратко, по делу, на русском языке.",
        ),
    )


config = load_config()
