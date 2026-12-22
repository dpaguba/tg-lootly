from pathlib import Path

import aiohttp
import pytest

from lootly.download import Downloader, DownloadFailed
from lootly.download.threads import NotAThreadsPost
from lootly.download.tools import Command

THREADS_POST = "https://www.threads.com/@zuck/post/DIE2cjxy0hO"


class FakeTools:
    def __init__(
        self, ytdlp: list[str] | None = None, gallerydl: list[str] | None = None, ytdlp_code: int = 0
    ):
        self.outputs = {"yt_dlp": ytdlp, "gallery_dl": gallerydl}
        self.codes = {"yt_dlp": ytdlp_code, "gallery_dl": 0}
        self.commands: list[Command] = []

    async def __call__(self, command: Command) -> int:
        self.commands.append(command)
        files = self.outputs[command.tool]
        if files is None:
            return 1
        folder = output_folder(command)
        for name in files:
            (folder / name).write_bytes(b"x")
        return self.codes[command.tool]

    def args_of(self, tool: str) -> list[str]:
        return next(command.args for command in self.commands if command.tool == tool)


def output_folder(command: Command) -> Path:
    args = command.args
    if "-D" in args:
        return Path(args[args.index("-D") + 1])
    return Path(args[args.index("-o") + 1]).parent


async def allow_all(url: str) -> bool:
    return True


def downloader(tools: FakeTools, **options) -> Downloader:
    return Downloader(run=tools, is_allowed=allow_all, **options)


async def test_uses_yt_dlp_result_for_regular_sites(tmp_path):
    tools = FakeTools(ytdlp=["clip.mp4"], gallerydl=["other.jpg"])
    files = await downloader(tools).download("https://www.tiktok.com/@a/video/1", tmp_path)
    assert [f.name for f in files] == ["clip.mp4"]


async def test_falls_back_to_gallery_dl_when_yt_dlp_fails(tmp_path):
    tools = FakeTools(ytdlp=None, gallerydl=["pic.jpg"])
    files = await downloader(tools).download("https://www.reddit.com/r/a/comments/1/x/", tmp_path)
    assert [f.name for f in files] == ["pic.jpg"]


async def test_audio_only_result_falls_through_to_gallery_dl(tmp_path):
    tools = FakeTools(ytdlp=["slideshow.mp3"], gallerydl=["1.jpg", "2.jpg"])
    files = await downloader(tools).download("https://www.tiktok.com/@a/photo/1", tmp_path)
    assert [f.name for f in files] == ["1.jpg", "2.jpg"]


async def test_instagram_photo_post_counts_even_though_yt_dlp_exits_with_error(tmp_path):
    tools = FakeTools(ytdlp=["01_ABC.jpg"], ytdlp_code=1, gallerydl=["wrong.jpg"])
    files = await downloader(tools).download("https://www.instagram.com/p/ABC/", tmp_path)
    assert [f.name for f in files] == ["01_ABC.jpg"]


async def test_instagram_asks_yt_dlp_for_post_images(tmp_path):
    tools = FakeTools()
    with pytest.raises(DownloadFailed):
        await downloader(tools).download("https://www.instagram.com/p/ABC/", tmp_path)
    assert {"--write-thumbnail", "--ignore-no-formats-error"} <= set(tools.args_of("yt_dlp"))


async def test_other_sites_do_not_get_cover_images(tmp_path):
    tools = FakeTools()
    with pytest.raises(DownloadFailed):
        await downloader(tools).download("https://www.tiktok.com/@a/video/1", tmp_path)
    assert "--write-thumbnail" not in tools.args_of("yt_dlp")


async def test_raises_when_every_tool_fails(tmp_path):
    with pytest.raises(DownloadFailed):
        await downloader(FakeTools()).download("https://x.com/a/status/1", tmp_path)


async def test_tool_that_exits_cleanly_without_files_counts_as_failure(tmp_path):
    tools = FakeTools(ytdlp=[], gallerydl=["pic.jpg"])
    files = await downloader(tools).download("https://x.com/a/status/1", tmp_path)
    assert [f.name for f in files] == ["pic.jpg"]


async def test_tools_get_a_private_copy_of_the_cookies(tmp_path):
    cookies = tmp_path / "secret" / "cookies.txt"
    cookies.parent.mkdir()
    cookies.write_text("session")
    work = tmp_path / "work"
    work.mkdir()
    tools = FakeTools()
    with pytest.raises(DownloadFailed):
        await downloader(tools, cookies=cookies).download("https://x.com/a/status/1", work)

    for command in tools.commands:
        used = Path(command.args[command.args.index("--cookies") + 1])
        assert used.parent == work
        assert used.read_text() == "session"


async def test_refuses_links_into_the_local_network(tmp_path):
    tools = FakeTools(ytdlp=["cam.mp4"])
    with pytest.raises(DownloadFailed):
        await Downloader(run=tools).download("http://192.168.1.10/cam.mp4", tmp_path)
    assert tools.commands == []


async def test_threads_links_use_threads_fetcher(tmp_path):
    async def fake_threads(url, dest):
        path = dest / "threads_1.jpg"
        path.write_bytes(b"x")
        return [path]

    tools = FakeTools(ytdlp=["wrong.mp4"], gallerydl=["wrong.jpg"])
    files = await downloader(tools, threads_fetch=fake_threads).download(THREADS_POST, tmp_path)
    assert [f.name for f in files] == ["threads_1.jpg"]


async def test_threads_post_without_media_counts_as_failed(tmp_path):
    async def empty_threads(url, dest):
        return []

    with pytest.raises(DownloadFailed):
        await downloader(FakeTools(), threads_fetch=empty_threads).download(THREADS_POST, tmp_path)


@pytest.mark.parametrize(
    "error", [aiohttp.ClientConnectionError("down"), TimeoutError(), NotAThreadsPost("profile")]
)
async def test_threads_network_problems_count_as_failed(tmp_path, error):
    async def broken_threads(url, dest):
        raise error

    with pytest.raises(DownloadFailed):
        await downloader(FakeTools(), threads_fetch=broken_threads).download(THREADS_POST, tmp_path)
