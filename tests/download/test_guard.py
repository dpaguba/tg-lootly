import pytest

from lootly.download.guard import is_public_url


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:8080/x.jpg",
        "http://localhost/x.jpg",
        "http://192.168.1.10/cam.mp4",
        "http://10.0.0.5/file",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]/x",
        "https://[broken",
    ],
)
async def test_refuses_local_and_broken_addresses(url):
    assert not await is_public_url(url)


async def test_allows_public_address():
    assert await is_public_url("http://8.8.8.8/x.jpg")
