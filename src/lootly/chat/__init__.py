from aiogram import Router

from lootly.chat import group, private

router = Router(name="chat")
router.include_routers(private.router, group.router)
