TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "start": (
            "🔗 Send me a link to a post and I'll send back its photos and videos.\n\n"
            "🌐 Works with Instagram, Threads, TikTok, X, Reddit and Pinterest. "
            "Other sites often work too, just try.\n\n"
            "👥 Add me to a group and I'll pick up links to these sites there by myself."
        ),
        "working": "Downloading…",
        "no_link": "There's no link in this message. Send me the post URL.",
        "failed": "Couldn't get anything from this link: {url}\nThe post may be private or deleted.",
        "too_big": (
            "Some files were over 50 MB, and Telegram doesn't let bots send files that large. "
            "Skipped: {count}."
        ),
        "error": "Something broke on my side. Try again in a minute.",
    },
    "uk": {
        "start": (
            "🔗 Надішли посилання на пост, і я поверну фото й відео з нього.\n\n"
            "🌐 Працює з Instagram, Threads, TikTok, X, Reddit і Pinterest. "
            "Інші сайти теж часто працюють, просто спробуй.\n\n"
            "👥 Додай мене в групу, і я сам підхоплюватиму там посилання на ці сайти."
        ),
        "working": "Завантажую…",
        "no_link": "У повідомленні немає посилання. Надішли адресу поста.",
        "failed": (
            "Не вдалося нічого отримати з цього посилання: {url}\nМожливо, пост приватний або видалений."
        ),
        "too_big": (
            "Частина файлів більша за 50 MB, а Telegram не дає ботам надсилати такі великі файли. "
            "Пропущено: {count}."
        ),
        "error": "Щось зламалося з мого боку. Спробуй ще раз за хвилину.",
    },
}


NAME = "Lootly: Instagram, Threads, TikTok, X, Reddit, Pinterest"

PROFILE: dict[str, dict[str, str]] = {
    "en": {
        "short_description": (
            "📥 Downloads photos and videos from Instagram, Threads, TikTok, X, Reddit and Pinterest. "
            "👥 Works in groups too."
        ),
        "description": (
            "🔗 Send me a link to a post and I'll send back its photos and videos.\n\n"
            "🌐 Works with Instagram, Threads, TikTok, X, Reddit and Pinterest. "
            "Other sites often work too.\n\n"
            "👥 Add me to a group and I'll pick up links to these sites there by myself. "
            "I reply with the files and mark the message: 👍 when everything came through, "
            "🤷 when the post is private, deleted or has files over 50 MB (the Telegram limit for bots)."
        ),
    },
    "uk": {
        "short_description": (
            "📥 Завантажує фото й відео з Instagram, Threads, TikTok, X, Reddit і Pinterest. "
            "👥 Працює і в групах."
        ),
        "description": (
            "🔗 Надішли посилання на пост, і я поверну фото й відео з нього.\n\n"
            "🌐 Працює з Instagram, Threads, TikTok, X, Reddit і Pinterest. "
            "Інші сайти теж часто працюють.\n\n"
            "👥 Додай мене в групу, і я сам підхоплюватиму там посилання на ці сайти. "
            "Файли надішлю відповіддю, а на повідомлення поставлю 👍, якщо все вийшло, "
            "або 🤷, якщо пост приватний, видалений чи має файли понад 50 MB (це ліміт Telegram для ботів)."
        ),
    },
}


def language(code: str | None) -> str:
    return "uk" if (code or "").lower().startswith("uk") else "en"


def text(key: str, code: str | None, **values: object) -> str:
    return TEXTS[language(code)][key].format(**values)
