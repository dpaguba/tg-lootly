from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from lootly.media import is_photo, is_video

MB = 1024 * 1024
UPLOAD_LIMIT = 50 * MB
PHOTO_LIMIT = 10 * MB
ALBUM_SIZE = 10

BatchKind = Literal["media", "document"]


@dataclass
class Batch:
    kind: BatchKind
    files: list[Path]


@dataclass
class Plan:
    batches: list[Batch] = field(default_factory=list)
    too_big: list[Path] = field(default_factory=list)


def plan_delivery(files: list[Path]) -> Plan:
    plan = Plan()
    media: list[Path] = []
    documents: list[Path] = []
    for path in files:
        size = path.stat().st_size
        if size > UPLOAD_LIMIT:
            plan.too_big.append(path)
        elif is_video(path) or (is_photo(path) and size <= PHOTO_LIMIT):
            media.append(path)
        else:
            documents.append(path)
    plan.batches = _albums(media, "media") + _albums(documents, "document")
    return plan


def _albums(files: list[Path], kind: BatchKind) -> list[Batch]:
    return [Batch(kind, files[start : start + ALBUM_SIZE]) for start in range(0, len(files), ALBUM_SIZE)]
