"""Prototype of the HTML widgets (Bot API 10.4) — admins only.

/widget <the /weather arguments> [hourly] — the forecast as a widget
/widget_check — what the Telegram app supports (theme, width, requests)
Widgets work in production only in the private chat with the bot.
"""
from html import escape
from datetime import datetime

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, WidgetQuery

from bot import bot
from filters.is_admin import IsAdmin
from filters.is_private_chat_type import IsPrivateChatType
from utils.commands import (
    get_arguments_from_,
    get_weather_data_by_,
    get_weather_error_message_by_,
)
from utils.weather.meteoprog import get_forecast_by_
from utils.widgets import (
    get_widget_size,
    is_widget_size_ok,
    get_weather_widget_html_by_,
)
from utils.widgets.check import CHECK_WIDGET_HTML


router = Router()


@router.message(IsAdmin(), IsPrivateChatType(), Command("widget"))
async def handle_widget_command(message: Message) -> None:
    """Handles the /widget command."""
    args = get_arguments_from_(message.text)
    hourly = bool(args) and args[-1].lower() == "hourly"
    if hourly:
        args.pop()
    if not args:
        await message.answer(
            "Usage: <code>/widget ua meteoprog київ завтра</code> "
            "(the /weather arguments, + <code>hourly</code> at the end)"
        )
        return
    data = await get_weather_data_by_(args)
    if isinstance(data, str):
        await message.answer(get_weather_error_message_by_(data))
        return
    if data["weather_provider"] != "meteoprog":
        await message.answer("Widgets are only for meteoprog.")
        return

    forecast = get_forecast_by_({**data, "hourly": hourly})
    html = get_weather_widget_html_by_(forecast)
    size, compressed_size = get_widget_size(html)
    size_text = f"{size} B, {compressed_size} B compressed (max 4096)"
    if not is_widget_size_ok(html):
        await message.answer(f"Too big: {size_text}")
        return
    await bot.send_widget(
        message.chat.id, html=html, caption=escape(forecast.title)
    )
    await message.answer(f"<i>Widget size: {size_text}</i>")


@router.message(IsAdmin(), IsPrivateChatType(), Command("widget_check"))
async def handle_widget_check_command(message: Message) -> None:
    """Handles the /widget_check command."""
    await bot.send_widget(
        message.chat.id,
        html=CHECK_WIDGET_HTML,
        caption="Widget check",
        allow_queries=True,
    )


@router.widget_query(IsAdmin())
async def handle_widget_query(widget_query: WidgetQuery) -> None:
    """Answers the request of the check widget."""
    await bot.answer_widget_query(
        widget_query.id,
        data=f"pong {widget_query.data} {datetime.now():%H:%M:%S}",
    )
