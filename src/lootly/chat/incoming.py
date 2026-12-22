from aiogram import F
from aiogram.enums import ChatType, MessageEntityType
from aiogram.types import Message

from lootly.links import extract_urls

MAX_LINKS = 3
IN_PRIVATE = F.chat.type == ChatType.PRIVATE
IN_GROUP = F.chat.type.in_({ChatType.GROUP, ChatType.SUPERGROUP})


def language_of(message: Message) -> str | None:
    return message.from_user.language_code if message.from_user else None


def links_in(message: Message) -> list[str]:
    body = message.text or message.caption or ""
    entities = message.entities or message.caption_entities or []
    hidden = [entity.url for entity in entities if entity.type == MessageEntityType.TEXT_LINK and entity.url]
    return extract_urls(" ".join([body, *hidden]))
