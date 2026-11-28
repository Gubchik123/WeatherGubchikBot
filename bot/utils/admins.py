import logging

from aiogram import Bot
from aiogram.types import FSInputFile

from bot import bot
from data.config import ADMINS


async def notify_admins_on_startup_of_(bot: Bot) -> None:
    """Notifies admins on bot startup."""
    for admin in ADMINS:
        try:
            await bot.send_message(admin, "Bot started!")
        except Exception as err:
            logging.exception(err)


async def send_to_admins(*messages: str) -> None:
    """Sends the given messages to all admins
    (a message ending with ".txt" is a path of a file to send)."""
    for admin_chat_id in ADMINS:
        for message in messages:
            if message.endswith(".txt"):
                await bot.send_document(
                    admin_chat_id, document=FSInputFile(message)
                )
            else:
                await bot.send_message(admin_chat_id, text=message)
