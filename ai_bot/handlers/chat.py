"""Main chat handler — forwards messages to Claude."""

import logging

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.types import Message

from ai_bot.config import config
from ai_bot.database.db import Database
from ai_bot.services.claude import ask_claude
from ai_bot.services.limits import check_limit

logger = logging.getLogger(__name__)
router = Router()

MAX_TG_MESSAGE = 4096


@router.message(F.text)
async def handle_message(message: Message, db: Database) -> None:
    user = message.from_user
    if not user or not message.text:
        return

    db_user = await db.get_or_create_user(
        user.id,
        username=user.username or "",
        first_name=user.first_name or "",
        default_limit=config.default_daily_limit,
    )
    is_admin = bool(db_user["is_admin"]) or user.id in config.admin_ids

    allowed, used, limit = await check_limit(db, user.id, is_admin)
    if not allowed:
        await message.answer(
            f"Лимит исчерпан ({used}/{limit} сообщений сегодня).\n"
            "Попробуй завтра или попроси админа увеличить лимит.",
        )
        return

    await message.bot.send_chat_action(chat_id=message.chat.id, action=ChatAction.TYPING)

    # Build conversation context
    history = await db.get_conversation(user.id)
    history.append({"role": "user", "content": message.text})

    # Trim context to max length
    if len(history) > config.max_context_messages:
        history = history[-config.max_context_messages :]

    role_name = await db.get_role(user.id)
    response_text = await ask_claude(history, role_name)

    history.append({"role": "assistant", "content": response_text})
    await db.save_conversation(user.id, history)
    await db.increment_usage(user.id)

    # Split long messages
    for i in range(0, len(response_text), MAX_TG_MESSAGE):
        chunk = response_text[i : i + MAX_TG_MESSAGE]
        await message.answer(chunk)
