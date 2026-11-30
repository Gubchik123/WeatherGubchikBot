"""Mailing subscription by the /mailing command with arguments."""
from aiogram.types import Message

from .mock_user import MockUser
from .db.models import User
from .db.crud.mailing import (
    get_mailing_by_,
    create_mailing_for_,
    delete_mailing_for_,
)
from .db.crud.user import get_user_by_, create_user_by_, update_user_with_


async def subscribe_or_update_mailing_by_(
    message: Message, data: dict
) -> None:
    """Subscribes or updates (replaces) the mailing of the message chat.
    The user and their settings are kept."""
    user = await _get_or_create_user_by_(message, data)
    if message.chat.type != "private":
        # * The language / provider of the arguments are the chat's settings
        await update_user_with_(
            user.chat_id,
            locale=data["lang_code"],
            weather_provider=data["weather_provider"],
        )
    if await get_mailing_by_(user_chat_id=user.chat_id) is not None:
        await delete_mailing_for_(user.chat_id)
    await create_mailing_for_(user.chat_id, data)


async def _get_or_create_user_by_(message: Message, data: dict) -> User:
    """Returns the user or channel of the message (creates if it's new)."""
    user = await get_user_by_(message.chat.id)
    if user is not None:
        return user
    if message.chat.type == "private":
        return await create_user_by_(message.from_user)
    return await create_user_by_(
        MockUser(
            id=message.chat.id,
            username=message.chat.username,
            full_name=message.chat.title,
        ),
        locale=data["lang_code"],
        weather_provider=data["weather_provider"],
    )
