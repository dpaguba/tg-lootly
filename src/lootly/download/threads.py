import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import aiohttp
from yarl import URL

from lootly.links import on_domain

DOMAINS = ("threads.net", "threads.com")
POST_PATH = re.compile(r"^/(@[\w.]+/post|t)/([\w-]+)")
SHARE_PATH = re.compile(r"^/share/[\w-]+")
VOID_TAGS = frozenset({"img", "source", "br", "hr", "meta", "link", "input", "wbr", "track"})
EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "video/mp4": ".mp4"}
MAX_MEDIA = 10
MAX_BYTES = 200 * 1024 * 1024
CHUNK_SIZE = 64 * 1024
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=60)


class NotAThreadsPost(ValueError):
    pass


def is_threads_url(url: str) -> bool:
    return on_domain(url, *DOMAINS) and bool(POST_PATH.match(_path(url)) or SHARE_PATH.match(_path(url)))


def is_share_link(url: str) -> bool:
    return on_domain(url, *DOMAINS) and bool(SHARE_PATH.match(_path(url)))


def embed_url(url: str) -> str:
    match = POST_PATH.match(_path(url))
    if not match:
        raise NotAThreadsPost(url)
    return f"https://www.threads.com/{match.group(1)}/{match.group(2)}/embed"


def _path(url: str) -> str:
    return urlsplit(url).path


class _MediaCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.urls: list[str] = []
        self._open_tags: list[tuple[str, bool]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if self._is_post_media(tag):
            self._add(attributes.get("src"))
        if tag not in VOID_TAGS:
            self._open_tags.append((tag, "MediaContainer" in (attributes.get("class") or "")))

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self._open_tags) - 1, -1, -1):
            if self._open_tags[index][0] == tag:
                del self._open_tags[index:]
                return

    def _is_post_media(self, tag: str) -> bool:
        if tag == "video":
            return True
        if not self._inside_media_container():
            return False
        inside_video = self._inside("video")
        return (tag == "img" and not inside_video) or (tag == "source" and inside_video)

    def _inside_media_container(self) -> bool:
        return any(is_container for _, is_container in self._open_tags)

    def _inside(self, tag: str) -> bool:
        return any(name == tag for name, _ in self._open_tags)

    def _add(self, url: str | None) -> None:
        if url and url not in self.urls:
            self.urls.append(url)


def parse_embed(html: str) -> list[str]:
    collector = _MediaCollector()
    collector.feed(html)
    return collector.urls


async def fetch(url: str, dest: Path) -> list[Path]:
    async with aiohttp.ClientSession(timeout=REQUEST_TIMEOUT) as session:
        return await download(url, dest, session)


async def download(url: str, dest: Path, session: aiohttp.ClientSession) -> list[Path]:
    if is_share_link(url):
        url = await _resolve_redirect(url, session)
    async with session.get(embed_url(url)) as response:
        response.raise_for_status()
        html = await response.text()
    return await fetch_media(session, parse_embed(html)[:MAX_MEDIA], dest)


async def _resolve_redirect(url: str, session: aiohttp.ClientSession) -> str:
    async with session.get(url, allow_redirects=True) as response:
        return str(response.url)


async def fetch_media(
    session: aiohttp.ClientSession, media_urls: list[str], dest: Path, max_bytes: int = MAX_BYTES
) -> list[Path]:
    files = []
    for index, media_url in enumerate(media_urls, start=1):
        async with session.get(URL(media_url, encoded=True)) as response:
            response.raise_for_status()
            path = dest / f"threads_{index}{_extension(response)}"
            if await _save(response, path, max_bytes):
                files.append(path)
    return files


def _extension(response: aiohttp.ClientResponse) -> str:
    return EXTENSIONS.get(response.content_type, ".bin")


async def _save(response: aiohttp.ClientResponse, path: Path, max_bytes: int) -> bool:
    if (response.content_length or 0) > max_bytes:
        return False
    written = 0
    with path.open("wb") as file:
        async for chunk in response.content.iter_chunked(CHUNK_SIZE):
            written += len(chunk)
            if written > max_bytes:
                break
            file.write(chunk)
    if written > max_bytes:
        path.unlink()
        return False
    return True
