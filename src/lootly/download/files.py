import re
from pathlib import Path

from lootly.media import is_audio, is_video

LEFTOVER_SUFFIXES = frozenset({".part", ".ytdl", ".json", ".txt", ".temp", ".tmp"})
DIGITS = re.compile(r"(\d+)")


def media_files(folder: Path) -> list[Path]:
    files = [path for path in folder.iterdir() if _is_result(path)]
    return sorted(_without_video_covers(files), key=_natural_order)


def _is_result(path: Path) -> bool:
    return (
        path.is_file()
        and not path.name.startswith(".")
        and path.suffix.lower() not in LEFTOVER_SUFFIXES
        and not is_audio(path)
    )


def _without_video_covers(files: list[Path]) -> list[Path]:
    video_names = {path.stem for path in files if is_video(path)}
    return [path for path in files if is_video(path) or path.stem not in video_names]


def _natural_order(path: Path) -> list[int | str]:
    return [int(part) if part.isdigit() else part for part in DIGITS.split(path.name)]
