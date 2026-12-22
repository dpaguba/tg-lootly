# Lootly

Telegram bot that sends back the photos and videos from a post. Send it a link from Instagram, Threads, TikTok, X, Reddit or Pinterest, or add it to a group and it picks the links up there.

**Try it: [@GetLootlyBot](https://t.me/GetLootlyBot)**

![Lootly](src/lootly/assets/cover.png)

| Site | Tool |
|---|---|
| Threads | own parser of the public embed page (`download/threads.py`) |
| Instagram | yt-dlp (photos through its thumbnail option), then gallery-dl |
| TikTok, X, Reddit, Pinterest and the rest | yt-dlp, then gallery-dl |

## Private chat and groups

In a private chat the bot tries any link (up to three per message), shows "Downloading…" and explains what went wrong if nothing came back.

In a group it:

- reacts only to links from Instagram, Threads, TikTok, X, Reddit and Pinterest
- puts 👀 on the message while it downloads, then 👍 if everything was sent or 🤷 if something failed or was over 50 MB (✅ and ❌ are not among the reactions bots may use)
- sends the photos and videos as a reply to that message
- writes nothing else: no "downloading", no errors, no answer to `/start`

To see ordinary messages in groups the bot needs privacy mode off: @BotFather → `/setprivacy` → Disable. Telegram applies it when the bot joins, so re-add the bot to groups it was in before. Making the bot a group admin works too.

## Run

```bash
cp .env.example .env   # put the BotFather token into BOT_TOKEN
uv run lootly          # or: uv run python -m lootly
```

Needs `ffmpeg` on PATH: yt-dlp uses it to merge video and audio.

## Tests and checks

```bash
uv run pytest
uv run ruff check src tests
uv run ruff format --check src tests
```

`tests/test_style.py` fails on any comment or docstring in `src/` and `tests/`. Explanations belong in this README; the code says what it does through names.

## Layout

```
src/lootly/
  app.py            start-up: settings, Telegram connection, profile sync, polling
  config.py         Settings from environment variables
  profile.py        keeps the public name and descriptions in sync with texts.py
  texts.py          every user-facing text, English and Ukrainian
  links.py          finding links in text, domains, which sites count as social
  media.py          photo, video and audio file types
  delivery.py       how files are grouped for sending (albums, documents, too big)
  chat/
    private.py      /start and links in private chats
    group.py        links in groups, reactions
    pipeline.py     one link: download, plan, send; turns every failure into a Result
    incoming.py     reading a message: links, language, chat type filters
    outgoing.py     sending batches and reactions to Telegram
  download/
    downloader.py   picks the source: Threads parser or yt-dlp, then gallery-dl
    tools.py        yt-dlp and gallery-dl command lines, running them with a timeout
    files.py        which downloaded files count as results, in carousel order
    threads.py      Threads embed page parser and media download
    guard.py        refuses links that point into a local network
  assets/           avatar and the cover picture
```

`chat` depends on `download`, never the other way round. Each handler gets a `Pipeline` from the dispatcher, so tests pass in a fake downloader and a fake message.

## How the tricky parts work

**Instagram without login.** gallery-dl gets 401 from the REST API. yt-dlp still reads the post but skips photos ("no video formats"). With `--write-thumbnail` it saves each photo in full size, and with `--ignore-no-formats-error` it goes through the whole carousel. It still exits with code 1 on photo posts, so any files on disk count as success. A picture with the same name as a video is that video's cover and is dropped.

**Carousel order.** yt-dlp names files `<position>_<id>`; the ids alone sort in the wrong order. gallery-dl numbers its files, and files are sorted with numbers compared as numbers, so item 10 comes after item 9.

**TikTok slideshows.** yt-dlp returns only the background audio for them. Audio files never count as a result, so the downloader moves on to gallery-dl, which gets the photos.

**Threads.** Neither yt-dlp nor gallery-dl supports it, and the normal post page has no media for logged-out visitors. The public embed page (`/embed`, the one Meta documents for websites) does. Media sits inside elements whose class contains `MediaContainer`. `threads.com/share/...` links redirect to the post with a different code, so the redirect is followed first. Video URLs on the CDN are signed over the exact query string: aiohttp would rewrite `%2F` as `/` and get 403, so they are requested with `encoded=True`. Files are streamed to disk and dropped past 200 MB.

**Photos Telegram refuses.** `sendPhoto` rejects images with extreme proportions (a long screenshot, a tall infographic). When Telegram refuses a media batch, the same files go again as documents.

**Local network.** In a private chat any link is tried, so a link like `http://192.168.1.10/...` would make the bot fetch something from the network it runs in and send it to a stranger. Links whose host resolves to a loopback, private, link-local or reserved address are refused. A public page that redirects into the local network is not caught by this check.

**Cookies.** Both tools write the cookie file back when they exit. Each download gets its own copy, so parallel downloads cannot overwrite each other's session.

**Timeouts.** Each tool runs in its own process group and the whole group is killed after 180 s, so an ffmpeg started by yt-dlp does not stay behind.

**Profile.** The bot's public name and descriptions live in `texts.py`. On start the bot compares them with what Telegram has and sends only the ones that changed; Telegram rate-limits these calls. The picture above the description and the one sent with the /start text is `assets/cover.png`. Bot API cannot set the description picture, so after changing the file upload it in BotFather by hand (Edit Bot → Edit Description Picture). Telegram Web K does not show bot descriptions at all; Web A and the apps do.

## Limits

- Telegram lets bots upload files up to 50 MB (photos up to 10 MB, bigger ones go as documents). Larger files are skipped and the user gets a note.
- yt-dlp always picks the best quality, so a long video can be skipped as too big even when a smaller version would fit.
- Posts on X with both photos and a video: yt-dlp returns only the video.
- Instagram starts asking for a login once there is enough traffic from one IP. Export cookies of a spare account to a Netscape `cookies.txt` and set `COOKIES_FILE`.

## License

MIT. See [LICENSE](LICENSE).
