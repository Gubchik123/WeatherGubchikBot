from datetime import datetime
from typing import Optional, Dict, Any, Awaitable, Callable

from aiogram.types import CallbackQuery, InaccessibleMessage
from aiogram.exceptions import TelegramBadRequest
from aiogram.dispatcher.middlewares.base import BaseMiddleware


class CallbackQueryTimeoutMiddleware(BaseMiddleware):
    """Middleware for ignoring buttons of too old messages."""

    def __init__(self, minutes: Optional[int] = 5):
        """Calls the parent class constructor and sets the timeout in minutes."""
        super().__init__()
        self._minutes = minutes

    async def __call__(
        self,
        handler: Callable[[CallbackQuery, Dict[str, Any]], Awaitable[Any]],
        callback_query: CallbackQuery,
        data: Dict[str, Any],
    ) -> Any:
        """Removes the buttons of a message older than the specified time
        instead of handling the callback query."""
        message = callback_query.message
        if isinstance(message, InaccessibleMessage):
            # * Deleted or too old: nothing to edit, only answer
            await callback_query.answer("🕐")
            return
        if (
            message is not None
            and message.date.timestamp() + 60 * self._minutes
            < datetime.now().timestamp()
        ):
            await callback_query.answer("🕐")
            try:
                # * Only the keyboard: editing the text would drop formatting
                await message.edit_reply_markup(reply_markup=None)
            except TelegramBadRequest:
                pass  # Message is not modified / deleted / can't be edited
            return
        return await handler(callback_query, data)
