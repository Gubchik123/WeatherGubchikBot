from typing import Dict, List, Tuple, Union

from sqlalchemy import update, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Mailing, User
from ..db import LocalSession, add_commit_and_refresh

from .weather_provider_info import get_or_create_weather_provider_info_by_


mailings_cache: Dict[int, Mailing] = {}


async def create_mailing_for_(user_id: int, state_data: dict) -> None:
    """Creates a new mailing."""
    weather_provider_info = await get_or_create_weather_provider_info_by_(
        state_data
    )
    await add_commit_and_refresh(
        Mailing(
            id_user_id=user_id,
            mute=state_data["mute"],
            city=state_data["city_title"],
            time_int=state_data["time_int"],
            time_title=state_data["time_title"],
            weather_provider_info_id=weather_provider_info.id,
        )
    )


async def _get_mailing_by_(
    session: AsyncSession, user_chat_id: int
) -> Union[Mailing, None]:
    """Returns mailing by the given session and user chat id."""
    return await session.scalar(
        select(Mailing).where(Mailing.id_user_id == user_chat_id)
    )


async def get_mailing_by_(user_chat_id: int) -> Union[Mailing, None]:
    """Returns mailing by the given user chat id."""
    if user_chat_id in mailings_cache:
        return mailings_cache[user_chat_id]

    async with LocalSession() as session:
        mailing = await _get_mailing_by_(session, user_chat_id)
        if mailing is not None:
            mailings_cache[user_chat_id] = mailing
    return mailing


async def get_mailings_with_users() -> List[Tuple[Mailing, User]]:
    """Returns all mailings with their users (for the mailing job)."""
    async with LocalSession() as session:
        rows = await session.execute(
            select(Mailing, User).join(
                User, Mailing.id_user_id == User.chat_id
            )
        )
        return [(mailing, user) for mailing, user in rows.unique()]


async def update_mailing_with_(user_chat_id: int, **fields) -> None:
    """Updates the mailing by the given user chat id with the given fields."""
    async with LocalSession() as session:
        await session.execute(
            update(Mailing)
            .where(Mailing.id_user_id == user_chat_id)
            .values(**fields)
        )
        await session.commit()

    if user_chat_id in mailings_cache:
        for field, value in fields.items():
            setattr(mailings_cache[user_chat_id], field, value)


async def update_mailing_period(user_chat_id: int, data: dict) -> None:
    """Updates the period of the mailing for the given user chat id."""
    mailing = await get_mailing_by_(user_chat_id)
    data["city"] = mailing.weather_provider_info.city
    weather_provider_info = await get_or_create_weather_provider_info_by_(data)

    await _update_mailing_(
        user_chat_id,
        time_title=data["time_title"],
        weather_provider_info_id=weather_provider_info.id,
    )


async def update_mailing_city(
    user_chat_id: int, city: str, city_title: str
) -> None:
    """Updates the city of the mailing for the given user chat id."""
    mailing = await get_mailing_by_(user_chat_id)
    weather_provider_info = await get_or_create_weather_provider_info_by_(
        {
            "city": city,
            "time": mailing.weather_provider_info.time,
            "type": mailing.weather_provider_info.type,
        }
    )
    await _update_mailing_(
        user_chat_id,
        city=city_title,
        weather_provider_info_id=weather_provider_info.id,
    )


async def _update_mailing_(user_chat_id: int, **fields) -> None:
    """Updates the mailing and drops it from the cache
    (to get the new weather provider info)."""
    async with LocalSession() as session:
        await session.execute(
            update(Mailing)
            .where(Mailing.id_user_id == user_chat_id)
            .values(**fields)
        )
        await session.commit()
    mailings_cache.pop(user_chat_id, None)


async def delete_mailing_for_(user_chat_id: int) -> None:
    """Deletes the mailing for the given user chat id
    (UnmappedInstanceError if there is no mailing)."""
    async with LocalSession() as session:
        mailing = await _get_mailing_by_(session, user_chat_id)
        await session.delete(mailing)
        await session.commit()

    mailings_cache.pop(user_chat_id, None)
