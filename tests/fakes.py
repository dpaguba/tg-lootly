import asyncio
from pathlib import Path
from types import SimpleNamespace

from lootly.chat.pipeline import Pipeline
from lootly.delivery import MB
from lootly.download import DownloadFailed


class FakeMessage:
    def __init__(self, body: str = "", chat_type: str = "private", message_id: int = 7) -> None:
        self.text = body
        self.caption = None
        self.entities = None
        self.caption_entities = None
        self.message_id = message_id
        self.chat = SimpleNamespace(type=chat_type)
        self.from_user = SimpleNamespace(language_code="en")
        self.calls: list[tuple[str, tuple, dict]] = []

    def __getattr__(self, name: str):
        if not name.startswith(("reply", "answer", "react")):
            raise AttributeError(name)

        async def record(*args, **kwargs):
            self.calls.append((name, args, kwargs))
            return FakeMessage()

        return record

    async def delete(self) -> None:
        pass

    def names(self) -> list[str]:
        return [name for name, _, _ in self.calls]

    def replies(self) -> list[str]:
        return [args[0] for name, args, _ in self.calls if name == "reply"]

    def reactions(self) -> list[str]:
        return ["".join(r.emoji for r in args[0]) for name, args, _ in self.calls if name == "react"]


class FakeDownloader:
    def __init__(self, outcomes: dict[str, str] | None = None, default: str = "photo") -> None:
        self.outcomes = outcomes or {}
        self.default = default
        self.urls: list[str] = []

    async def download(self, url: str, dest: Path) -> list[Path]:
        self.urls.append(url)
        outcome = self.outcomes.get(url, self.default)
        if outcome == "crash":
            raise RuntimeError("boom")
        if outcome == "nothing":
            raise DownloadFailed(url)
        photo = dest / "photo.jpg"
        photo.write_bytes(b"jpg")
        if outcome == "too_big":
            video = dest / "video.mp4"
            with video.open("wb") as file:
                file.truncate(60 * MB)
            return [photo, video]
        return [photo]


def pipeline_with(downloader: FakeDownloader) -> Pipeline:
    return Pipeline(downloader, asyncio.Semaphore(1))
