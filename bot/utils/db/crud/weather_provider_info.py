from typing import Union

from sqlalchemy import select

from ..models import WeatherProviderInfo
from ..db import LocalSession, add_commit_and_refresh


async def get_weather_provider_info_by_(
    city: str, time: str, type: str
) -> Union[WeatherProviderInfo, None]:
    """Returns weather provider info by the given city, time, and type."""
    async with LocalSession() as session:
        return await session.scalar(
            select(WeatherProviderInfo).where(
                WeatherProviderInfo.city == city,
                WeatherProviderInfo.time == time,
                WeatherProviderInfo.type == type,
            )
        )


async def get_or_create_weather_provider_info_by_(
    state_data: dict,
) -> WeatherProviderInfo:
    """Returns the weather provider info of the search data
    (creates it if there is no such one)."""
    weather_provider_info = await get_weather_provider_info_by_(
        state_data["city"], state_data["time"], state_data["type"]
    )
    if not weather_provider_info:
        weather_provider_info = await add_commit_and_refresh(
            WeatherProviderInfo(
                city=state_data["city"],
                time=state_data["time"],
                type=state_data["type"],
            )
        )
    return weather_provider_info
