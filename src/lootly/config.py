import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MAX_PARALLEL = 3


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    token: str
    cookies: Path | None
    max_parallel: int

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> "Settings":
        token = env.get("BOT_TOKEN")
        if not token:
            raise ConfigError(
                "BOT_TOKEN is not set. Copy .env.example to .env and put the BotFather token there."
            )
        cookies = env.get("COOKIES_FILE")
        return cls(
            token=token,
            cookies=Path(cookies) if cookies else None,
            max_parallel=int(env.get("MAX_PARALLEL") or DEFAULT_MAX_PARALLEL),
        )
