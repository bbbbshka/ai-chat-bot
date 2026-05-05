"""Entry point — sets up AI chat bot, dispatcher, and starts polling."""

import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties

from ai_bot.config import config
from ai_bot.database.db import Database
from ai_bot.handlers import admin, chat, commands

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    if not config.bot_token:
        logger.error("BOT_TOKEN is not set!")
        return
    if not config.anthropic_api_key:
        logger.error("ANTHROPIC_API_KEY is not set!")
        return

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode="HTML"),
    )

    dp = Dispatcher()

    db = Database(config.db_path)
    await db.connect()

    # Mark config admins in DB
    for admin_id in config.admin_ids:
        await db.get_or_create_user(admin_id, default_limit=config.default_daily_limit)
        await db.set_admin(admin_id, True)

    # Inject database dependency
    dp["db"] = db

    # Register routers (order matters: commands first, then admin, then chat as catch-all)
    dp.include_router(commands.router)
    dp.include_router(admin.router)
    dp.include_router(chat.router)

    logger.info("AI Chat Bot starting...")
    logger.info("Model: %s", config.model_name)
    logger.info("Daily limit: %s messages", config.default_daily_limit)
    if config.admin_ids:
        logger.info("Admin IDs: %s", config.admin_ids)

    try:
        await dp.start_polling(bot)
    finally:
        await db.close()
        await bot.session.close()
