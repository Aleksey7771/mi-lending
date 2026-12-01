import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import MenuButtonWebApp, WebAppInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from zoneinfo import ZoneInfo

from config import BOT_TOKEN, MINI_APP_URL
from handlers import catalog, common, content, dialog_notification, kp, kp_auto, price, style, voice
from middleware.owner import OwnerOnlyMiddleware
from polling.max_dialog_loop import run_max_dialog_loop
from agents.analyst import send_morning_digest


logging.basicConfig(level=logging.INFO)
logging.getLogger("polling.max_dialog_loop").setLevel(logging.DEBUG)


async def main() -> None:
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Security: only ALLOWED_USER_ID can interact with this bot
    dp.message.middleware(OwnerOnlyMiddleware())

    dp.include_router(catalog.router)
    dp.include_router(content.router)
    dp.include_router(price.router)
    dp.include_router(kp.router)
    dp.include_router(kp_auto.router)
    dp.include_router(style.router)
    dp.include_router(dialog_notification.router)
    dp.include_router(voice.router)
    dp.include_router(common.router)  # catchall last

    if MINI_APP_URL:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(text="Открыть сайт", web_app=WebAppInfo(url=MINI_APP_URL))
        )

    scheduler = AsyncIOScheduler(timezone=ZoneInfo("Asia/Vladivostok"))
    scheduler.add_job(send_morning_digest, "cron", hour=6, minute=0, args=[bot])
    scheduler.start()

    asyncio.create_task(run_max_dialog_loop(bot))
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
