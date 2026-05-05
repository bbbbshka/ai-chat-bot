"""Admin panel with inline buttons for managing user limits."""

import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from ai_bot.config import config
from ai_bot.database.db import Database

logger = logging.getLogger(__name__)
router = Router()

# ── Helpers ──


def is_admin(user_id: int, db_user: dict | None = None) -> bool:
    if user_id in config.admin_ids:
        return True
    if db_user and db_user.get("is_admin"):
        return True
    return False


def admin_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Пользователи", callback_data="adm:users")],
            [InlineKeyboardButton(text="Выдать лимит", callback_data="adm:grant")],
            [InlineKeyboardButton(text="Статистика", callback_data="adm:stats")],
        ]
    )


# ── /admin ──


@router.message(Command("admin"))
async def cmd_admin(message: Message, db: Database) -> None:
    user = message.from_user
    if not user:
        return
    db_user = await db.get_or_create_user(user.id, default_limit=config.default_daily_limit)
    if not is_admin(user.id, db_user):
        await message.answer("Нет доступа.")
        return

    await message.answer("<b>Панель администратора</b>", reply_markup=admin_keyboard())


# ── Callback: users list ──


@router.callback_query(F.data == "adm:users")
async def cb_users(callback: CallbackQuery, db: Database) -> None:
    user = callback.from_user
    if not user or not is_admin(user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    users = await db.get_all_users()
    if not users:
        await callback.answer("Пользователей нет", show_alert=True)
        return

    lines: list[str] = ["<b>Пользователи:</b>\n"]
    for u in users[:20]:
        today_usage = await db.get_today_usage(u["user_id"])
        name = u["username"] or u["first_name"] or str(u["user_id"])
        admin_mark = " [admin]" if u["is_admin"] else ""
        lines.append(
            f"<code>{u['user_id']}</code> @{name}{admin_mark} "
            f"— {today_usage}/{u['daily_limit']}"
        )

    buttons: list[list[InlineKeyboardButton]] = []
    for u in users[:10]:
        name = u["username"] or u["first_name"] or str(u["user_id"])
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"+50 для @{name}",
                    callback_data=f"adm:add50:{u['user_id']}",
                )
            ]
        )
    buttons.append([InlineKeyboardButton(text="<< Назад", callback_data="adm:back")])

    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )
    await callback.answer()


# ── Callback: grant limits ──


@router.callback_query(F.data == "adm:grant")
async def cb_grant(callback: CallbackQuery, db: Database) -> None:
    user = callback.from_user
    if not user or not is_admin(user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    users = await db.get_all_users()
    if not users:
        await callback.answer("Пользователей нет", show_alert=True)
        return

    buttons: list[list[InlineKeyboardButton]] = []
    for u in users[:15]:
        if u["is_admin"]:
            continue
        name = u["username"] or u["first_name"] or str(u["user_id"])
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"+50 @{name} (лимит: {u['daily_limit']})",
                    callback_data=f"adm:add50:{u['user_id']}",
                ),
                InlineKeyboardButton(
                    text="+100",
                    callback_data=f"adm:add100:{u['user_id']}",
                ),
            ]
        )
    buttons.append([InlineKeyboardButton(text="<< Назад", callback_data="adm:back")])

    await callback.message.edit_text(
        "<b>Выдать лимит</b>\nНажми кнопку, чтобы увеличить дневной лимит:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )
    await callback.answer()


# ── Callback: add 50 / 100 ──


@router.callback_query(F.data.startswith("adm:add"))
async def cb_add_limit(callback: CallbackQuery, db: Database) -> None:
    user = callback.from_user
    if not user or not is_admin(user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    parts = (callback.data or "").split(":")
    if len(parts) != 3:
        await callback.answer("Ошибка", show_alert=True)
        return

    amount = 50 if "50" in parts[1] else 100
    try:
        target_id = int(parts[2])
    except ValueError:
        await callback.answer("Ошибка", show_alert=True)
        return

    target = await db.get_or_create_user(target_id, default_limit=config.default_daily_limit)
    new_limit = target["daily_limit"] + amount
    await db.set_user_limit(target_id, new_limit)

    target_name = target["username"] or target["first_name"] or str(target_id)
    await callback.answer(
        f"Лимит @{target_name} увеличен на {amount} (новый: {new_limit})",
        show_alert=True,
    )

    # Refresh the admin panel
    await callback.message.edit_text(
        f"Лимит @{target_name} теперь: <b>{new_limit}</b>/день",
        reply_markup=admin_keyboard(),
    )


# ── Callback: stats ──


@router.callback_query(F.data == "adm:stats")
async def cb_stats(callback: CallbackQuery, db: Database) -> None:
    user = callback.from_user
    if not user or not is_admin(user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    stats = await db.get_stats()
    await callback.message.edit_text(
        f"<b>Статистика бота</b>\n\n"
        f"Пользователей: {stats['users']}\n"
        f"Сообщений сегодня: {stats['today_messages']}\n"
        f"Сообщений всего: {stats['total_messages']}\n"
        f"Модель: <code>{config.model_name}</code>",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="<< Назад", callback_data="adm:back")]
            ]
        ),
    )
    await callback.answer()


# ── Callback: back ──


@router.callback_query(F.data == "adm:back")
async def cb_back(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "<b>Панель администратора</b>",
        reply_markup=admin_keyboard(),
    )
    await callback.answer()
