"""Claude (Anthropic) API client."""

import logging

import anthropic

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
    """Send messages to Claude and return the response text."""
    client_kwargs: dict = {"api_key": config.anthropic_api_key}
    if config.api_base_url:
        client_kwargs["base_url"] = config.api_base_url
    client = anthropic.AsyncAnthropic(**client_kwargs)
    system = get_system_prompt(role_name)

    try:
        response = await client.messages.create(
            model=config.model_name,
            max_tokens=4096,
            system=system,
            messages=messages,
        )
        return response.content[0].text
    except anthropic.APIStatusError as exc:
        logger.error("Claude API error: %s", exc)
        return f"Ошибка API: {exc.message}"
    except anthropic.APIConnectionError:
        logger.error("Claude API connection error")
        return "Не удалось подключиться к API. Попробуйте позже."
