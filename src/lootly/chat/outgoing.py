import logging
from pathlib import Path

from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.types import (
    FSInputFile,
    InputMediaDocument,
    InputMediaPhoto,
    InputMediaVideo,
    Message,
    ReactionTypeEmoji,
    ReplyParameters,
)

from lootly.delivery import Batch, BatchKind
from lootly.media import is_video

log = logging.getLogger(__name__)


async def send_batch(message: Message, batch: Batch, reply_to: ReplyParameters | None = None) -> None:
    try:
        await _send(message, batch, reply_to)
    except TelegramBadRequest as error:
        if batch.kind == "document":
            raise
        log.info("Telegram rejected the media (%s), sending them as documents", error.message)
        await _send(message, Batch("document", batch.files), reply_to)


async def set_reaction(message: Message, emoji: str) -> None:
    try:
        await message.react([ReactionTypeEmoji(emoji=emoji)])
    except TelegramAPIError as error:
        log.info("could not set reaction %s: %s", emoji, error)


async def _send(message: Message, batch: Batch, reply_to: ReplyParameters | None) -> None:
    if len(batch.files) > 1:
        album = [_album_item(path, batch.kind) for path in batch.files]
        await message.answer_media_group(album, reply_parameters=reply_to)
        return
    path = batch.files[0]
    file = FSInputFile(path)
    if batch.kind == "document":
        await message.answer_document(file, reply_parameters=reply_to)
    elif is_video(path):
        await message.answer_video(file, supports_streaming=True, reply_parameters=reply_to)
    else:
        await message.answer_photo(file, reply_parameters=reply_to)


def _album_item(path: Path, kind: BatchKind) -> InputMediaDocument | InputMediaPhoto | InputMediaVideo:
    file = FSInputFile(path)
    if kind == "document":
        return InputMediaDocument(media=file)
    if is_video(path):
        return InputMediaVideo(media=file, supports_streaming=True)
    return InputMediaPhoto(media=file)
