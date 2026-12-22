from pathlib import Path

from lootly.chat.private import on_private_message, on_start
from lootly.texts import text
from tests.fakes import FakeDownloader, FakeMessage, pipeline_with

INSTAGRAM = "https://www.instagram.com/p/ABC/"
YOUTUBE = "https://www.youtube.com/watch?v=abc"


async def handle(message: FakeMessage, downloader: FakeDownloader) -> None:
    await on_private_message(message, pipeline_with(downloader))


async def test_start_sends_cover_picture_with_welcome_text():
    message = FakeMessage("/start")
    await on_start(message)

    [(name, args, kwargs)] = message.calls
    assert name == "answer_photo"
    assert kwargs["caption"] == text("start", "en")
    assert Path(args[0].path).is_file()


async def test_explains_missing_link():
    message = FakeMessage("hello")
    await handle(message, FakeDownloader())
    assert message.replies() == [text("no_link", "en")]


async def test_tries_any_site_and_answers_without_quoting():
    message, downloader = FakeMessage(YOUTUBE), FakeDownloader()
    await handle(message, downloader)

    assert downloader.urls == [YOUTUBE]
    [photo] = [kwargs for name, _, kwargs in message.calls if name == "answer_photo"]
    assert photo["reply_parameters"] is None


async def test_reports_link_with_nothing_to_download():
    message = FakeMessage(INSTAGRAM)
    await handle(message, FakeDownloader(default="nothing"))
    assert message.replies() == [text("working", "en"), text("failed", "en", url=INSTAGRAM)]


async def test_reports_files_over_the_upload_limit():
    message = FakeMessage(INSTAGRAM)
    await handle(message, FakeDownloader(default="too_big"))
    assert message.replies()[-1] == text("too_big", "en", count=1)


async def test_error_on_one_link_does_not_stop_the_next():
    first, second = "https://x.com/a/status/1", "https://x.com/a/status/2"
    message, downloader = FakeMessage(f"{first} {second}"), FakeDownloader({first: "crash"})
    await handle(message, downloader)

    assert downloader.urls == [first, second]
    assert text("error", "en") in message.replies()
    assert "answer_photo" in message.names()


async def test_takes_at_most_three_links():
    links = " ".join(f"https://x.com/a/status/{number}" for number in range(5))
    message, downloader = FakeMessage(links), FakeDownloader()
    await handle(message, downloader)
    assert len(downloader.urls) == 3
