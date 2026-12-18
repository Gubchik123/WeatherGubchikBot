import logging

from aiogram import Router, F
from aiogram.types import Message
from aiogram.exceptions import TelegramBadRequest

from bot import bot
from utils.mock_user import MockUser
from utils.db.crud.user import get_user_by_, move_user_to_
from filters.is_private_chat_type import IsPrivateChatType

from .users.commands.help import send_help_message_to_
from .users.commands.moon import send_moon_phase_by_
from .users.weather.from_command import handle_weather_command_with_arguments
from .users.mailing.from_command import handle_mailing_command_with_arguments
from .users.mailing.unsubscribe import unsubscribe_mailing_for_


channels_router = Router()

COMMANDS_REGEXP = r"^/(help|moon|weather|mailing|unsubscribe_mailing)@"


@channels_router.message(F.migrate_to_chat_id)
async def handle_group_migration(message: Message):
    """Handles a group upgraded to a supergroup (moves it to the new id)."""
    if await move_user_to_(message.migrate_to_chat_id, message.chat.id):
        logging.info(
            f"{message.chat.id} migrated to {message.migrate_to_chat_id}"
        )


@channels_router.channel_post(F.text.regexp(COMMANDS_REGEXP))
@channels_router.message(~IsPrivateChatType(), F.text.regexp(COMMANDS_REGEXP))
async def handle_channels_command(message: Message):
    """Handles the commands in the groups and channels."""
    bot_info = await bot.me()
    if bot_info.username not in message.text:
        return

    try:
        await message.delete()
    except TelegramBadRequest:
        pass  # No rights to delete messages

    command_handler = {
        "help": send_help_message_to_,
        "moon": send_moon_phase_by_,
        # * In groups and channels these commands always have arguments
        "weather": handle_weather_command_with_arguments,
        "mailing": handle_mailing_command_with_arguments,
        "unsubscribe_mailing": handle_unsubscribe_mailing_command,
    }.get(message.text.split("@")[0][1:])

    try:
        await command_handler(message)
    except TelegramBadRequest as e:
        logging.error(f"in the channel '{message.chat.title}' {str(e)}")


async def handle_unsubscribe_mailing_command(message: Message):
    """Handles the /unsubscribe_mailing command."""
    user = await get_user_by_(message.chat.id)
    if user is None:
        return  # The chat has never subscribed
    await unsubscribe_mailing_for_(
        MockUser(
            id=user.chat_id, username=user.username, full_name=user.full_name
        )
    )
