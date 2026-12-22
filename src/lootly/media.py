from pathlib import Path

PHOTO_SUFFIXES = frozenset({".jpg", ".jpeg", ".png", ".webp"})
VIDEO_SUFFIXES = frozenset({".mp4", ".mov", ".m4v"})
AUDIO_SUFFIXES = frozenset({".mp3", ".m4a", ".aac", ".opus", ".ogg", ".wav", ".flac"})


def is_photo(path: Path) -> bool:
    return path.suffix.lower() in PHOTO_SUFFIXES


def is_video(path: Path) -> bool:
    return path.suffix.lower() in VIDEO_SUFFIXES


def is_audio(path: Path) -> bool:
    return path.suffix.lower() in AUDIO_SUFFIXES
