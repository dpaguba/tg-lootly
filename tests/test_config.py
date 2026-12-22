from pathlib import Path

import pytest

from lootly.config import DEFAULT_MAX_PARALLEL, ConfigError, Settings


def test_reads_everything_from_the_environment():
    settings = Settings.from_env({"BOT_TOKEN": "t", "COOKIES_FILE": "/x/cookies.txt", "MAX_PARALLEL": "5"})
    assert settings == Settings(token="t", cookies=Path("/x/cookies.txt"), max_parallel=5)


def test_cookies_and_parallel_downloads_are_optional():
    settings = Settings.from_env({"BOT_TOKEN": "t", "COOKIES_FILE": "", "MAX_PARALLEL": ""})
    assert settings.cookies is None
    assert settings.max_parallel == DEFAULT_MAX_PARALLEL


def test_missing_token_is_a_clear_error():
    with pytest.raises(ConfigError, match="BOT_TOKEN"):
        Settings.from_env({})
