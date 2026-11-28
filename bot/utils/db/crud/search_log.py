from typing import List, Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import SearchLog
from ..db import LocalSession, commit_and_refresh


async def _get_search_log_by_(
    session: AsyncSession, user_chat_id: int, city: str, locale: str
) -> SearchLog:
    """Returns user by the given session, user chat id and city."""
    return await session.scalar(
        select(SearchLog).where(
            SearchLog.user_id == user_chat_id,
            SearchLog.city == city,
            SearchLog.locale == locale,
        )
    )


async def create_search_log(
    user_chat_id: int, city: str, locale: str
) -> SearchLog:
    """Creates search log in database by the given user chat id and city
    (or counts one more search of the city)."""
    city = city.split("(")[0].strip()

    async with LocalSession() as session:
        search_log = await _get_search_log_by_(
            session, user_chat_id, city, locale
        )
        if search_log is None:
            search_log = SearchLog(
                user_id=user_chat_id, city=city, locale=locale
            )
            session.add(search_log)
        else:
            search_log.count += 1
        return await commit_and_refresh(session, search_log)


async def get_search_logs_of_(
    user_chat_id: int, locale: Optional[str] = None
) -> List[SearchLog]:
    """Returns the user's search logs (of the given locale, if any),
    the most frequent first."""
    query = select(SearchLog).where(SearchLog.user_id == user_chat_id)
    if locale is not None:
        query = query.where(SearchLog.locale == locale)
    async with LocalSession() as session:
        return list(
            await session.scalars(query.order_by(SearchLog.count.desc()))
        )


async def get_last_search_cities_by_(
    user_chat_id: int, locale: str
) -> List[str]:
    """Returns the user's searched cities of the locale, most frequent first."""
    return [
        log.city for log in await get_search_logs_of_(user_chat_id, locale)
    ]


async def delete_search_cities(
    user_chat_id: int, cities: List[str], locale: str
) -> None:
    """Deletes search log cities by the given user chat id and cities."""
    async with LocalSession() as session:
        await session.execute(
            delete(SearchLog).where(
                SearchLog.user_id == user_chat_id,
                SearchLog.locale == locale,
                SearchLog.city.in_(cities),
            )
        )
        await session.commit()
