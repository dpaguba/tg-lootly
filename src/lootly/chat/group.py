from aiogram import F, Router
from aiogram.types import Message, ReplyParameters

from lootly.chat.incoming import IN_GROUP, MAX_LINKS, links_in
from lootly.chat.outgoing import set_reaction
from lootly.chat.pipeline import Pipeline
from lootly.links import is_social

WORKING = "👀"
DONE = "👍"
FAILED = "🤷"

router = Router(name="group")
router.message.filter(IN_GROUP)


@router.message(F.text | F.caption)
async def on_group_message(message: Message, pipeline: Pipeline) -> None:
    urls = [url for url in links_in(message) if is_social(url)][:MAX_LINKS]
    if not urls:
        return
    await set_reaction(message, WORKING)
    reply_to = ReplyParameters(message_id=message.message_id, allow_sending_without_reply=True)
    results = [await pipeline.deliver(message, url, reply_to) for url in urls]
    await set_reaction(message, DONE if all(result.complete for result in results) else FAILED)
