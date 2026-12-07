import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from admin_handlers import admin_router
from client_handlers import client_router
from config import BOT_TOKEN, DB_PATH
from database import Database


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    )

    db = Database(DB_PATH)
    await db.init()

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp["db"] = db

    dp.include_router(admin_router)
    dp.include_router(client_router)

    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Бот-бриф запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
