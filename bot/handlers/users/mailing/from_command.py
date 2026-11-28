import asyncio

from aiogram.types import Message

from data.config import ADMINS
from utils.admins import send_to_admins
from utils.mailing import subscribe_or_update_mailing_by_
from utils.commands import (
    get_arguments_from_,
    get_mailing_data_by_,
    get_mailing_error_message_by_,
)


async def handle_mailing_command_with_arguments(message: Message):
    """Handles the /mailing command with arguments."""
    result = await get_mailing_data_by_(get_arguments_from_(message.text))

    if isinstance(result, str):
        await message.answer(get_mailing_error_message_by_(result))
        return
    await subscribe_or_update_mailing_by_(message, result)
    if message.chat.id not in ADMINS:
        asyncio.create_task(
            send_to_admins(
                f"ℹ️ '{message.chat.title or message.from_user.full_name}' "
                f"{message.chat.type} (<code>{message.chat.id}</code>) "
                "subscribe to or update mailing."
            )
        )
