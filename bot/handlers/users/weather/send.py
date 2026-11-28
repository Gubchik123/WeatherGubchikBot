import logging
import asyncio
from pprint import pformat
from types import ModuleType

from aiogram.utils.i18n import gettext as _
from aiogram.types import Message, BufferedInputFile

from bot import bot
from handlers.users.menu import handle_menu
from utils.admins import ADMINS, send_to_admins
from utils.db.crud.user import get_user_by_
from utils.db.crud.search_log import create_search_log
from utils.weather import get_weather_provider_module_by_
from utils.weather.request import WeatherProviderServerError
from utils.weather.graph import get_generated_temp_graph_image
from utils.error import (
    send_message_about_error,
    send_weather_provider_server_error,
    get_error_name_of_,
)


async def send_weather_forecast_by_(message: Message, data: dict):
    """Sends weather forecast to user (creates search log)."""
    await _send_weather_forecast_by_(message, data)
    try:
        await create_search_log(
            message.chat.id, data["city_title"], data["lang_code"]
        )
    except Exception as error:  # * Not critical: the forecast is sent
        logging.exception(error)


async def _send_weather_forecast_by_(message: Message, data: dict):
    """Sends weather forecast to user."""
    user = await get_user_by_(message.chat.id)
    weather_provider_module = get_weather_provider_module_by_(
        user.weather_provider
    )
    await send_weather_forecast_with_(message, weather_provider_module, data)
    await handle_menu(message)

    if message.chat.id not in ADMINS:
        asyncio.create_task(
            send_to_admins(
                f"ℹ️ {user.full_name} (<code>{user.chat_id}</code>) "
                f"got weather in {data['city_title']} ({data['time_title']})."
            )
        )


async def send_weather_forecast_with_(
    message: Message, weather_provider_module: ModuleType, data: dict
):
    """Sends weather forecast to user with weather provider module."""
    info = {}
    try:
        weather_text = (
            weather_provider_module.get_information_about_weather_by_(data)
        )
        # ! Copy the module-level parsing state before any await:
        # ! another user's request can overwrite it meanwhile
        info = dict(weather_provider_module.INFO.__dict__)
        about_many_days = weather_provider_module.INFO.about_many_days
        max_temps = dict(weather_provider_module.MAX_TEMPS)
        min_temps = dict(weather_provider_module.MIN_TEMPS)

        bot_me = await bot.me()
        suffix = (
            f"@{bot_me.username}" if message.chat.type == "channel" else ""
        )
        await message.answer(weather_text + suffix, parse_mode="HTML")
        # Send temperature graph for multi-day forecasts
        if about_many_days:
            await message.answer_photo(
                BufferedInputFile(
                    get_generated_temp_graph_image(max_temps, min_temps),
                    filename="weather_temperature_graph.png",
                )
            )
    except WeatherProviderServerError as error:
        await send_weather_provider_server_error(message, error)
    except Exception as error:
        await send_message_about_error(
            message,
            str(error),
            error_place=(
                f" {get_error_name_of_(error)} during parsing"
                f" {pformat(info or data)}"
            ),
        )
