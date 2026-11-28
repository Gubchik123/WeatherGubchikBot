import asyncio

from aiogram import Router, F, types

from utils.admins import send_to_admins
from utils.weather import get_weather_provider_module_by_
from utils.commands import get_weather_data_by_, get_weather_error_message_by_


inline_router = Router()


@inline_router.inline_query(F.query.strip().split().len() == 4)
async def handle_inline_query(inline_query: types.InlineQuery):
    """Handles inline query to process like the weather command with args."""
    data = await get_weather_data_by_(inline_query.query.strip().split())
    if isinstance(data, str):
        await _answer_with_(inline_query, get_weather_error_message_by_(data))
        return

    module = get_weather_provider_module_by_(data["weather_provider"])
    weather_forecast = module.get_information_about_weather_by_(data)
    await _answer_with_(
        inline_query, weather_forecast, title=weather_forecast.split("\n\n")[0]
    )
    asyncio.create_task(
        send_to_admins(
            "ℹ️ Someone got weather through inline query in "
            f"{data['city_title']} ({data['time_title']})."
        )
    )


async def _answer_with_(
    inline_query: types.InlineQuery, text: str, title: str = ""
) -> None:
    """Answers the inline query with one article of the given text."""
    await inline_query.answer(
        [
            types.InlineQueryResultArticle(
                id="1",
                title=title or text,
                input_message_content=types.InputTextMessageContent(
                    message_text=text
                ),
            )
        ]
    )
