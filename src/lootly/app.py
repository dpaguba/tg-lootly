import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import User
from dotenv import load_dotenv

from lootly.chat import router
from lootly.chat.pipeline import Pipeline
from lootly.config import ConfigError, Settings
from lootly.download import Downloader
from lootly.profile import sync_profile

log = logging.getLogger("lootly")


async def wait_for_telegram(bot: Bot) -> User:
    while True:
        try:
            return await bot.get_me()
        except TelegramRetryAfter as flood:
            log.warning("Telegram asks to wait %ss before starting", flood.retry_after)
            await asyncio.sleep(flood.retry_after)


async def run(settings: Settings) -> None:
    bot = Bot(settings.token)
    pipeline = Pipeline(Downloader(cookies=settings.cookies), asyncio.Semaphore(settings.max_parallel))
    dispatcher = Dispatcher(pipeline=pipeline)
    dispatcher.include_router(router)
    try:
        me = await wait_for_telegram(bot)
        await sync_profile(bot)
        log.info("running as @%s", me.username)
        await dispatcher.start_polling(bot)
    finally:
        await bot.session.close()


def main() -> None:
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        settings = Settings.from_env()
    except ConfigError as error:
        raise SystemExit(str(error)) from None
    asyncio.run(run(settings))
