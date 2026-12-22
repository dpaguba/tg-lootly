import asyncio
import logging
import tempfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from aiogram.types import Message, ReplyParameters

from lootly.chat.outgoing import send_batch
from lootly.delivery import plan_delivery
from lootly.download import Downloader, DownloadFailed

log = logging.getLogger(__name__)


class Status(Enum):
    SENT = "sent"
    NOTHING_FOUND = "nothing_found"
    ERROR = "error"


@dataclass(frozen=True)
class Result:
    status: Status
    skipped: int = 0

    @property
    def complete(self) -> bool:
        return self.status is Status.SENT and self.skipped == 0


@dataclass
class Pipeline:
    downloader: Downloader
    limit: asyncio.Semaphore

    async def deliver(self, message: Message, url: str, reply_to: ReplyParameters | None = None) -> Result:
        try:
            return await self._deliver(message, url, reply_to)
        except DownloadFailed:
            log.info("nothing downloaded from %s", url)
            return Result(Status.NOTHING_FOUND)
        except Exception:
            log.exception("failed to deliver %s", url)
            return Result(Status.ERROR)

    async def _deliver(self, message: Message, url: str, reply_to: ReplyParameters | None) -> Result:
        async with self.limit:
            with tempfile.TemporaryDirectory(prefix="lootly-") as tmp:
                files = await self.downloader.download(url, Path(tmp))
                plan = plan_delivery(files)
                for batch in plan.batches:
                    await send_batch(message, batch, reply_to)
                return Result(Status.SENT, skipped=len(plan.too_big))
