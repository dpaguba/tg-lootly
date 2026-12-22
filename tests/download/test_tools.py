from pathlib import Path

from lootly.download.tools import Command, gallerydl, run_command, ytdlp

URL = "https://x.com/a/status/1"


def test_ytdlp_names_files_by_their_place_in_the_carousel(tmp_path):
    args = ytdlp(URL, tmp_path, None, photos_as_thumbnails=False).args
    output = Path(args[args.index("-o") + 1])
    assert output.parent == tmp_path
    assert output.name.startswith("%(playlist_index|0)02d_")


def test_url_always_comes_after_the_options(tmp_path):
    for command in (ytdlp(URL, tmp_path, None, False), gallerydl(URL, tmp_path, None)):
        assert command.args[-2:] == ["--", URL]


def test_cookies_are_passed_when_given(tmp_path):
    cookies = tmp_path / "cookies.txt"
    for command in (ytdlp(URL, tmp_path, cookies, False), gallerydl(URL, tmp_path, cookies)):
        assert command.args[command.args.index("--cookies") + 1] == str(cookies)


def test_command_runs_the_tool_as_a_python_module(tmp_path):
    assert Command("yt_dlp", ["--version"]).argv[1:] == ["-m", "yt_dlp", "--version"]


async def test_run_command_reports_the_exit_code():
    assert await run_command(Command("this_module_does_not_exist", [])) != 0
