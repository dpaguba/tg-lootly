from types import SimpleNamespace

import pytest

from lootly.chat.incoming import IN_GROUP, IN_PRIVATE, links_in
from tests.fakes import FakeMessage


def in_chat(chat_type: str) -> SimpleNamespace:
    return SimpleNamespace(chat=SimpleNamespace(type=chat_type))


@pytest.mark.parametrize("chat_type", ["group", "supergroup"])
def test_group_filter_matches_groups(chat_type):
    assert IN_GROUP.resolve(in_chat(chat_type))
    assert not IN_PRIVATE.resolve(in_chat(chat_type))


def test_private_filter_matches_private_chats():
    assert IN_PRIVATE.resolve(in_chat("private"))
    assert not IN_GROUP.resolve(in_chat("private"))


def test_links_include_urls_hidden_behind_words():
    message = FakeMessage("look at this")
    message.entities = [SimpleNamespace(type="text_link", url="https://www.instagram.com/p/ABC/")]
    assert links_in(message) == ["https://www.instagram.com/p/ABC/"]


def test_links_come_from_captions_too():
    message = FakeMessage()
    message.text = None
    message.caption = "https://x.com/a/status/1"
    assert links_in(message) == ["https://x.com/a/status/1"]
