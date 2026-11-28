import asyncio

from aiogram.types import Message

from data.config import ADMINS
from utils.admins import send_to_admins
from utils.weather import get_weather_provider_module_by_
from utils.commands import (
    get_arguments_from_,
    get_weather_data_by_,
    get_weather_error_message_by_,
)

from .send import send_weather_forecast_with_


async def handle_weather_command_with_arguments(message: Message):
    """Handles the /weather command with arguments."""
    data = await get_weather_data_by_(get_arguments_from_(message.text))

    if isinstance(data, str):
        await message.answer(get_weather_error_message_by_(data))
        return
    module = get_weather_provider_module_by_(data["weather_provider"])
    await send_weather_forecast_with_(message, module, data=data)
    if message.chat.id not in ADMINS:
        asyncio.create_task(
            send_to_admins(
                f"ℹ️ '{message.chat.title or message.from_user.full_name}' "
                f"{message.chat.type} "
                f"(<code>{message.chat.id}</code>) got weather in "
                f"{data['city_title']} ({data['time_title']})."
            )
        )
