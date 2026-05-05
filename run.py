"""Entry point — loads .env and starts the AI chat bot."""

from dotenv import load_dotenv

load_dotenv()

import asyncio  # noqa: E402

from ai_bot.main import main  # noqa: E402

if __name__ == "__main__":
    asyncio.run(main())
