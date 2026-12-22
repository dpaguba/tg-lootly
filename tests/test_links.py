import pytest

from lootly.links import extract_urls, host_of, is_social, on_domain


def test_finds_url_in_plain_text():
    text = "look at this https://www.instagram.com/reel/ABC123/ wow"
    assert extract_urls(text) == ["https://www.instagram.com/reel/ABC123/"]


def test_returns_empty_list_when_no_links():
    assert extract_urls("hello, no links here") == []


def test_strips_trailing_punctuation():
    text = "check https://www.threads.com/@zuck/post/DIE2cjxy0hO, and https://x.com/a/status/1)."
    assert extract_urls(text) == [
        "https://www.threads.com/@zuck/post/DIE2cjxy0hO",
        "https://x.com/a/status/1",
    ]


def test_removes_duplicates_keeping_order():
    text = "https://a.com/1 https://b.com/2 https://a.com/1"
    assert extract_urls(text) == ["https://a.com/1", "https://b.com/2"]


@pytest.mark.parametrize(
    "url",
    [
        "https://www.instagram.com/reel/ABC123/",
        "https://www.threads.com/share/AbC123xYz",
        "https://vm.tiktok.com/ZMabc123/",
        "https://x.com/a/status/1",
        "https://mobile.twitter.com/a/status/1",
        "https://www.reddit.com/r/a/comments/1/x/",
        "https://v.redd.it/abc",
        "https://de.pinterest.com/pin/123/",
        "https://www.pinterest.co.uk/pin/123/",
        "https://pin.it/abc",
    ],
)
def test_social_links_are_recognised(url):
    assert is_social(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=abc",
        "https://www.bbc.com/news/article",
        "https://notinstagram.com/p/abc",
        "https://instagram.com.evil.example/p/abc",
    ],
)
def test_other_links_are_not_social(url):
    assert not is_social(url)


def test_broken_url_has_no_host():
    assert host_of("https://[broken") == ""
    assert not is_social("https://[broken")


def test_on_domain_matches_subdomains_but_not_lookalikes():
    assert on_domain("https://m.tiktok.com/v/1", "tiktok.com")
    assert not on_domain("https://nottiktok.com/v/1", "tiktok.com")
