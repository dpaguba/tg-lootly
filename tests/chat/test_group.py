from lootly.chat.group import on_group_message
from tests.fakes import FakeDownloader, FakeMessage, pipeline_with

INSTAGRAM = "https://www.instagram.com/p/ABC/"


async def handle(message: FakeMessage, downloader: FakeDownloader) -> None:
    await on_group_message(message, pipeline_with(downloader))


async def test_ignores_messages_without_links():
    message, downloader = FakeMessage("hi all", "group"), FakeDownloader()
    await handle(message, downloader)
    assert message.calls == []
    assert downloader.urls == []


async def test_ignores_links_to_other_sites():
    message, downloader = FakeMessage("https://www.youtube.com/watch?v=abc", "supergroup"), FakeDownloader()
    await handle(message, downloader)
    assert message.calls == []
    assert downloader.urls == []


async def test_replies_to_the_link_with_media_and_marks_it_done():
    message = FakeMessage(f"look {INSTAGRAM}", "supergroup", message_id=42)
    await handle(message, FakeDownloader())

    assert message.names() == ["react", "answer_photo", "react"]
    assert message.reactions() == ["👀", "👍"]
    reply_to = message.calls[1][2]["reply_parameters"]
    assert reply_to.message_id == 42
    assert reply_to.allow_sending_without_reply


async def test_marks_failed_download_without_writing_text():
    message = FakeMessage(INSTAGRAM, "group")
    await handle(message, FakeDownloader(default="nothing"))
    assert message.names() == ["react", "react"]
    assert message.reactions() == ["👀", "🤷"]


async def test_marks_post_with_skipped_files_as_failed():
    message = FakeMessage(INSTAGRAM, "group")
    await handle(message, FakeDownloader(default="too_big"))
    assert message.names() == ["react", "answer_photo", "react"]
    assert message.reactions() == ["👀", "🤷"]


async def test_marks_unexpected_error_as_failed():
    message = FakeMessage(INSTAGRAM, "group")
    await handle(message, FakeDownloader(default="crash"))
    assert message.reactions() == ["👀", "🤷"]


async def test_error_on_one_link_does_not_stop_the_next():
    second = "https://www.tiktok.com/@a/video/1"
    message, downloader = FakeMessage(f"{INSTAGRAM} {second}", "group"), FakeDownloader({INSTAGRAM: "crash"})
    await handle(message, downloader)

    assert downloader.urls == [INSTAGRAM, second]
    assert "answer_photo" in message.names()
    assert message.reactions() == ["👀", "🤷"]


async def test_finds_social_link_after_other_links():
    others = " ".join(f"https://news.example/{number}" for number in range(3))
    message, downloader = FakeMessage(f"{others} {INSTAGRAM}", "group"), FakeDownloader()
    await handle(message, downloader)
    assert downloader.urls == [INSTAGRAM]
