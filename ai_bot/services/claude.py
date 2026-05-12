"""AI API client (OpenAI-compatible providers, default: Google Gemini)."""

import logging

from openai import AsyncOpenAI

from ai_bot.config import config

logger = logging.getLogger(__name__)

ROLES: dict[str, str] = {
    "assistant": "Ты — полезный AI-ассистент. Отвечай кратко, по делу, на русском языке.",
    "programmer": (
        "Ты — опытный программист. Помогаешь с кодом, архитектурой и дебагом. "
        "Пиши примеры кода, объясняй просто. Отвечай на русском."
    ),
    "copywriter": (
        "Ты — профессиональный копирайтер. Пишешь тексты для соцсетей, "
        "сайтов, рекламы. Стиль — живой, цепляющий. Отвечай на русском."
    ),
    "translator": (
        "Ты — профессиональный переводчик. Переводишь тексты между любыми языками. "
        "Сохраняешь стиль и смысл оригинала."
    ),
    "teacher": (
        "Ты — терпеливый учитель. Объясняешь сложные вещи простым языком "
        "с примерами и аналогиями. Отвечай на русском."
    ),
}


def get_system_prompt(role_name: str) -> str:
    return ROLES.get(role_name, config.system_prompt)


async def ask_claude(
    messages: list[dict],
    role_name: str = "assistant",
) -> str:
    """Send messages to AI and return the response text."""
    client = AsyncOpenAI(
        api_key=config.api_key,
        base_url=config.api_base_url,
    )
    system = get_system_prompt(role_name)

    api_messages = [{"role": "system", "content": system}] + messages

    try:
        response = await client.chat.completions.create(
            model=config.model_name,
            max_tokens=8192,
            messages=api_messages,
        )
        return response.choices[0].message.content or ""
    except Exception as exc:
        logger.error("AI API error: %s", exc)
        return f"Ошибка API: {exc}"
