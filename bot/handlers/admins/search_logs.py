from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command

from filters.is_admin import IsAdmin
from utils.decorators import command_argument_required
from utils.db.crud.search_log import get_search_logs_of_


router = Router()


@router.message(IsAdmin(), Command("user_search_logs"))
@command_argument_required(int)
async def handle_user_search_logs_command(
    message: Message, user_chat_id: int
) -> None:
    """Handles the /user_search_logs command."""
    text = ""
    args = message.text.strip().split(" ")
    locale = args[2] if len(args) > 2 else None
    search_logs = await get_search_logs_of_(user_chat_id, locale)

    for search_log in search_logs:
        text += (
            f"🏙 <code>{search_log.city}</code> ({search_log.locale})"
            f" - <b>{search_log.count}</b>\n"
        )
    await message.answer(text or "<i>No search logs found.</i>")
