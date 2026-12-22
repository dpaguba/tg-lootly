from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import SendPhoto, SetMessageReaction
from aiogram.types import InputMediaPhoto, InputMediaVideo

from lootly.chat.outgoing import send_batch, set_reaction
from lootly.delivery import Batch
from tests.fakes import FakeMessage


class PickyTelegram(FakeMessage):
    async def answer_photo(self, *args, **kwargs):
        self.calls.append(("answer_photo", args, kwargs))
        raise TelegramBadRequest(SendPhoto(chat_id=1, photo="x"), "Bad Request: PHOTO_INVALID_DIMENSIONS")

    async def react(self, *args, **kwargs):
        raise TelegramBadRequest(SetMessageReaction(chat_id=1, message_id=1), "Bad Request: REACTION_INVALID")


def make(tmp_path, name):
    path = tmp_path / name
    path.write_bytes(b"x")
    return path


async def test_single_photo_goes_as_photo(tmp_path):
    message = FakeMessage()
    await send_batch(message, Batch("media", [make(tmp_path, "a.jpg")]))
    assert message.names() == ["answer_photo"]


async def test_photos_and_videos_go_as_one_album(tmp_path):
    message = FakeMessage()
    await send_batch(message, Batch("media", [make(tmp_path, "a.jpg"), make(tmp_path, "b.mp4")]))

    [(name, args, _)] = message.calls
    assert name == "answer_media_group"
    assert [type(item) for item in args[0]] == [InputMediaPhoto, InputMediaVideo]


async def test_photo_telegram_rejects_is_resent_as_document(tmp_path):
    message = PickyTelegram()
    await send_batch(message, Batch("media", [make(tmp_path, "tall.png")]))
    assert message.names() == ["answer_photo", "answer_document"]


async def test_reaction_refused_by_the_chat_is_ignored():
    await set_reaction(PickyTelegram(), "👀")
