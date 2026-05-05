"""User-facing commands: /start, /help, /reset, /role, /mystats."""

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from ai_bot.config import config
from ai_bot.database.db import Database
from ai_bot.services.claude import ROLES

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, db: Database) -> None:
    user = message.from_user
    if not user:
        return
    await db.get_or_create_user(
        user.id,
        username=user.username or "",
        first_name=user.first_name or "",
        default_limit=config.default_daily_limit,
    )
    # Mark config admins
    if user.id in config.admin_ids:
        await db.set_admin(user.id, True)

    await message.answer(
        "<b>AI-ассистент</b>\n\n"
        "Просто напиши мне сообщение — я отвечу с помощью Claude AI.\n\n"
        "<b>Команды:</b>\n"
        "/reset — сбросить контекст диалога\n"
        "/role — сменить роль ИИ\n"
        "/mystats — моя статистика\n"
        "/help — справка",
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    roles_list = "\n".join(f"  <code>{name}</code> — {desc[:50]}..." for name, desc in ROLES.items())
    await message.answer(
        "<b>Справка</b>\n\n"
        "Напиши любое сообщение — ИИ ответит.\n"
        "Бот помнит контекст диалога.\n\n"
        "<b>Команды:</b>\n"
        "/reset — сбросить контекст\n"
        "/role <code>[имя]</code> — сменить роль\n"
        "/mystats — статистика использования\n\n"
        f"<b>Доступные роли:</b>\n{roles_list}",
    )


@router.message(Command("reset"))
async def cmd_reset(message: Message, db: Database) -> None:
    user = message.from_user
    if not user:
        return
    await db.clear_conversation(user.id)
    await message.answer("Контекст диалога сброшен.")


@router.message(Command("role"))
async def cmd_role(message: Message, db: Database) -> None:
    user = message.from_user
    if not user:
        return

    args = (message.text or "").split(maxsplit=1)
    if len(args) < 2 or not args[1].strip():
        current = await db.get_role(user.id)
        roles_list = "\n".join(
            f"  {'>' if name == current else ' '} <code>{name}</code>"
            for name in ROLES
        )
        await message.answer(
            f"<b>Текущая роль:</b> <code>{current}</code>\n\n"
            f"<b>Доступные роли:</b>\n{roles_list}\n\n"
            "Используй: /role <code>имя_роли</code>",
        )
        return

    role_name = args[1].strip().lower()
    if role_name not in ROLES:
        await message.answer(
            f"Роль <code>{role_name}</code> не найдена.\n"
            f"Доступные: {', '.join(ROLES.keys())}",
        )
        return

    await db.set_role(user.id, role_name)
    await message.answer(
        f"Роль изменена на <code>{role_name}</code>.\n"
        "Контекст диалога сброшен.",
    )


@router.message(Command("mystats"))
async def cmd_mystats(message: Message, db: Database) -> None:
    user = message.from_user
    if not user:
        return

    db_user = await db.get_or_create_user(user.id, default_limit=config.default_daily_limit)
    used_today = await db.get_today_usage(user.id)
    total = await db.get_total_usage(user.id)
    role = await db.get_role(user.id)
    is_admin = db_user["is_admin"] or user.id in config.admin_ids

    limit_text = "безлимит" if is_admin else f"{used_today}/{db_user['daily_limit']}"

    await message.answer(
        f"<b>Твоя статистика</b>\n\n"
        f"Сегодня: {limit_text}\n"
        f"Всего сообщений: {total}\n"
        f"Роль: <code>{role}</code>\n"
        f"Админ: {'да' if is_admin else 'нет'}",
    )
