import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from lootly.download.threads import (
    NotAThreadsPost,
    embed_url,
    fetch_media,
    is_share_link,
    is_threads_url,
    parse_embed,
)

AVATAR = "https://scontent.cdninstagram.com/v/t51.82787-19/avatar_n.jpg?stp=s150x150&amp;_nc_sid=1"
PHOTO_1 = "https://scontent.cdninstagram.com/v/t51.82787-15/one_n.webp?stp=dst-jpg&amp;_nc_sid=2"
PHOTO_2 = "https://scontent.cdninstagram.com/v/t51.82787-15/two_n.webp?stp=dst-jpg&amp;_nc_sid=3"
VIDEO = "https://scontent.cdninstagram.com/o1/v/t16/clip.mp4?efg=x&amp;_nc_sid=4"


def page(media: str) -> str:
    return f"""
    <html><body>
      <div class="HeaderContainer"><img class="img" src="{AVATAR}"></div>
      <div class="BodyTextContainer">post text</div>
      {media}
      <div class="Footer"><img src="https://static.cdninstagram.com/logo.png"></div>
    </body></html>
    """


@pytest.mark.parametrize(
    "url",
    [
        "https://www.threads.com/@zuck/post/DIE2cjxy0hO",
        "https://threads.net/@zuck/post/DIE2cjxy0hO?xmt=abc",
        "https://www.threads.net/t/CuXFPIeLLod",
        "https://www.threads.com/share/AbC123xYz",
    ],
)
def test_recognises_threads_links(url):
    assert is_threads_url(url)


def test_ignores_other_sites():
    assert not is_threads_url("https://www.instagram.com/p/DIE2cjxy0hO/")


def test_share_link_needs_resolving_first():
    assert is_share_link("https://www.threads.com/share/AbC123xYz")
    assert not is_share_link("https://www.threads.com/@zuck/post/DIE2cjxy0hO")


def test_embed_url_for_post_link_drops_query():
    assert (
        embed_url("https://threads.net/@zuck/post/DIE2cjxy0hO?xmt=abc&slof=1")
        == "https://www.threads.com/@zuck/post/DIE2cjxy0hO/embed"
    )


def test_embed_url_for_short_link():
    assert (
        embed_url("https://www.threads.net/t/CuXFPIeLLod/") == "https://www.threads.com/t/CuXFPIeLLod/embed"
    )


def test_parse_embed_returns_post_photos_without_avatar():
    html = page(
        f"""<div class="MediaContainer">
              <div class="SingleInnerMediaContainer"><img class="img" src="{PHOTO_1}"></div>
              <div class="SingleInnerMediaContainer"><img class="img" src="{PHOTO_2}"></div>
            </div>"""
    )
    assert parse_embed(html) == [PHOTO_1.replace("&amp;", "&"), PHOTO_2.replace("&amp;", "&")]


def test_parse_embed_prefers_video_source_over_its_poster():
    html = page(
        f"""<div class="SoloMediaContainer">
              <video poster="{PHOTO_1}"><source src="{VIDEO}" type="video/mp4"></video>
            </div>"""
    )
    assert parse_embed(html) == [VIDEO.replace("&amp;", "&")]


def test_parse_embed_returns_empty_list_for_text_post():
    assert parse_embed(page("")) == []


SIGNED_VIDEO = "/clip.mp4?_nc_vs=abc%2Fdef%3D&oh=00_sig&oe=6B2C4630"


async def test_fetch_media_sends_signed_cdn_url_unchanged(tmp_path):
    async def clip(request):
        if request.raw_path != SIGNED_VIDEO:
            return web.Response(status=403)
        return web.Response(body=b"video", content_type="video/mp4")

    app = web.Application()
    app.router.add_get("/clip.mp4", clip)
    async with TestServer(app) as server, aiohttp.ClientSession() as session:
        files = await fetch_media(session, [f"http://{server.host}:{server.port}{SIGNED_VIDEO}"], tmp_path)

    assert [f.name for f in files] == ["threads_1.mp4"]
    assert files[0].read_bytes() == b"video"


async def test_fetch_media_skips_file_over_the_size_limit(tmp_path):
    async def clip(request):
        return web.Response(body=b"0123456789", content_type="video/mp4")

    app = web.Application()
    app.router.add_get("/clip.mp4", clip)
    async with TestServer(app) as server, aiohttp.ClientSession() as session:
        url = f"http://{server.host}:{server.port}/clip.mp4"
        files = await fetch_media(session, [url], tmp_path, max_bytes=4)

    assert files == []
    assert list(tmp_path.iterdir()) == []


def test_embed_url_refuses_links_that_are_not_posts():
    with pytest.raises(NotAThreadsPost):
        embed_url("https://www.threads.com/@zuck")


def test_broken_url_is_not_a_threads_link():
    assert not is_threads_url("https://[broken")


async def test_fetch_media_stops_streaming_file_without_declared_size(tmp_path):
    async def clip(request):
        response = web.StreamResponse()
        response.content_type = "video/mp4"
        response.enable_chunked_encoding()
        await response.prepare(request)
        await response.write(b"0123456789")
        await response.write_eof()
        return response

    app = web.Application()
    app.router.add_get("/clip.mp4", clip)
    async with TestServer(app) as server, aiohttp.ClientSession() as session:
        url = f"http://{server.host}:{server.port}/clip.mp4"
        files = await fetch_media(session, [url], tmp_path, max_bytes=4)

    assert files == []
    assert list(tmp_path.iterdir()) == []
