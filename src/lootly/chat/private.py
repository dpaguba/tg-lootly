from contextlib import suppress
from pathlib import Path

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile, Message

from lootly.chat.incoming import IN_PRIVATE, MAX_LINKS, language_of, links_in
from lootly.chat.pipeline import Pipeline, Result, Status
from lootly.texts import text

COVER = Path(__file__).resolve().parent.parent / "assets" / "cover.png"

router = Router(name="private")
router.message.filter(IN_PRIVATE)


@router.message(CommandStart())
async def on_start(message: Message) -> None:
    await message.answer_photo(FSInputFile(COVER), caption=text("start", language_of(message)))


@router.message(F.text | F.caption)
async def on_private_message(message: Message, pipeline: Pipeline) -> None:
    language = language_of(message)
    urls = links_in(message)[:MAX_LINKS]
    if not urls:
        await message.reply(text("no_link", language))
        return
    progress = await message.reply(text("working", language))
    try:
        for url in urls:
            result = await pipeline.deliver(message, url)
            if notice := _notice(result, url, language):
                await message.reply(notice)
    finally:
        with suppress(TelegramAPIError):
            await progress.delete()


def _notice(result: Result, url: str, language: str | None) -> str | None:
    if result.status is Status.NOTHING_FOUND:
        return text("failed", language, url=url)
    if result.status is Status.ERROR:
        return text("error", language)
    if result.skipped:
        return text("too_big", language, count=result.skipped)
    return None
