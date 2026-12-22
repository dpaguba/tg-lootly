import shutil
from collections.abc import Awaitable, Callable
from pathlib import Path

import aiohttp

from lootly.download import threads, tools
from lootly.download.errors import DownloadFailed
from lootly.download.files import media_files
from lootly.download.guard import is_public_url
from lootly.links import on_domain

Runner = Callable[[tools.Command], Awaitable[int]]
ThreadsFetch = Callable[[str, Path], Awaitable[list[Path]]]
Guard = Callable[[str], Awaitable[bool]]


class Downloader:
    def __init__(
        self,
        run: Runner = tools.run_command,
        threads_fetch: ThreadsFetch = threads.fetch,
        is_allowed: Guard = is_public_url,
        cookies: Path | None = None,
    ) -> None:
        self.run = run
        self.threads_fetch = threads_fetch
        self.is_allowed = is_allowed
        self.cookies = cookies

    async def download(self, url: str, dest: Path) -> list[Path]:
        if not await self.is_allowed(url):
            raise DownloadFailed(url)
        if threads.is_threads_url(url):
            return await self._from_threads(url, dest)
        return await self._with_tools(url, dest)

    async def _from_threads(self, url: str, dest: Path) -> list[Path]:
        try:
            files = await self.threads_fetch(url, dest)
        except (aiohttp.ClientError, TimeoutError, threads.NotAThreadsPost) as error:
            raise DownloadFailed(url) from error
        if not files:
            raise DownloadFailed(url)
        return files

    async def _with_tools(self, url: str, dest: Path) -> list[Path]:
        cookies = self._private_cookies(dest)
        ytdlp_folder = dest / "ytdlp"
        gallerydl_folder = dest / "gallerydl"
        attempts = (
            (ytdlp_folder, tools.ytdlp(url, ytdlp_folder, cookies, on_domain(url, "instagram.com"))),
            (gallerydl_folder, tools.gallerydl(url, gallerydl_folder, cookies)),
        )
        for folder, command in attempts:
            folder.mkdir(parents=True, exist_ok=True)
            await self.run(command)
            if files := media_files(folder):
                return files
        raise DownloadFailed(url)

    def _private_cookies(self, dest: Path) -> Path | None:
        if not self.cookies:
            return None
        copy = dest / "cookies.txt"
        shutil.copyfile(self.cookies, copy)
        return copy
