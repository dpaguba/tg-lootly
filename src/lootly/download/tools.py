import asyncio
import logging
import os
import signal
import sys
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)

MAX_ITEMS = 10
MAX_FILESIZE = "200M"
TIMEOUT_SECONDS = 180
VIDEO_FORMAT = "bv*[ext=mp4][vcodec^=avc1]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b"
OUTPUT_TEMPLATE = "%(playlist_index|0)02d_%(id)s.%(ext)s"


@dataclass(frozen=True)
class Command:
    tool: str
    args: list[str]

    @property
    def argv(self) -> list[str]:
        return [sys.executable, "-m", self.tool, *self.args]


def ytdlp(url: str, folder: Path, cookies: Path | None, photos_as_thumbnails: bool) -> Command:
    args = [
        "--quiet",
        "--no-warnings",
        "--no-progress",
        "--playlist-items",
        f"1:{MAX_ITEMS}",
        "--max-filesize",
        MAX_FILESIZE,
        "-f",
        VIDEO_FORMAT,
        "--merge-output-format",
        "mp4",
        "-o",
        str(folder / OUTPUT_TEMPLATE),
    ]
    if photos_as_thumbnails:
        args += ["--ignore-no-formats-error", "--write-thumbnail"]
    return Command("yt_dlp", [*args, *_cookie_args(cookies), "--", url])


def gallerydl(url: str, folder: Path, cookies: Path | None) -> Command:
    args = ["--quiet", "--range", f"1-{MAX_ITEMS}", "--filesize-max", MAX_FILESIZE, "-D", str(folder)]
    return Command("gallery_dl", [*args, *_cookie_args(cookies), "--", url])


def _cookie_args(cookies: Path | None) -> list[str]:
    return ["--cookies", str(cookies)] if cookies else []


async def run_command(command: Command) -> int:
    process = await asyncio.create_subprocess_exec(
        *command.argv,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
        start_new_session=True,
    )
    try:
        _, stderr = await asyncio.wait_for(process.communicate(), TIMEOUT_SECONDS)
    except TimeoutError:
        _kill_process_group(process.pid)
        await process.wait()
        log.warning("%s timed out after %ss", command.tool, TIMEOUT_SECONDS)
        return -1
    if process.returncode:
        log.info("%s exited %s: %s", command.tool, process.returncode, stderr.decode(errors="replace")[-500:])
    return process.returncode or 0


def _kill_process_group(pid: int) -> None:
    with suppress(ProcessLookupError):
        os.killpg(pid, signal.SIGKILL)
