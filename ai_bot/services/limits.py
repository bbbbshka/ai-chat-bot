"""Rate-limiting helpers."""

from ai_bot.database.db import Database


async def check_limit(db: Database, user_id: int, is_admin: bool) -> tuple[bool, int, int]:
    """Check if user is within daily limit.

    Returns (allowed, used_today, daily_limit).
    Admins always get unlimited access.
    """
    if is_admin:
        used = await db.get_today_usage(user_id)
        return True, used, 0

    user = await db.get_or_create_user(user_id)
    limit = user["daily_limit"]
    used = await db.get_today_usage(user_id)

    return used < limit, used, limit
