import re
from urllib.parse import urlsplit

URL_PATTERN = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
TRAILING_PUNCTUATION = ".,;:!?)]}>'\""
SOCIAL_DOMAINS = (
    "instagram.com",
    "instagr.am",
    "threads.net",
    "threads.com",
    "tiktok.com",
    "x.com",
    "twitter.com",
    "reddit.com",
    "redd.it",
    "pin.it",
)
PINTEREST_HOST = re.compile(r"(^|\.)pinterest\.(com|[a-z]{2}|co\.[a-z]{2}|com\.[a-z]{2})$")


def extract_urls(text: str) -> list[str]:
    urls: list[str] = []
    for match in URL_PATTERN.finditer(text or ""):
        url = match.group(0).rstrip(TRAILING_PUNCTUATION)
        if url and url not in urls:
            urls.append(url)
    return urls


def host_of(url: str) -> str:
    try:
        return urlsplit(url).hostname or ""
    except ValueError:
        return ""


def on_domain(url: str, *domains: str) -> bool:
    host = host_of(url)
    return any(host == domain or host.endswith(f".{domain}") for domain in domains)


def is_social(url: str) -> bool:
    return on_domain(url, *SOCIAL_DOMAINS) or bool(PINTEREST_HOST.search(host_of(url)))
