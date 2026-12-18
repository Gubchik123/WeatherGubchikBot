from typing import Dict, Union, List, Optional

from sqlalchemy import update, delete, select, func
from sqlalchemy.ext.asyncio import AsyncSession
from aiogram.types import User as TelegramUser

from ..models import User, Mailing, SearchLog
from ..db import LocalSession, add_commit_and_refresh
from .mailing import mailings_cache


users_cache: Dict[int, User] = {}


async def _get_user_by_(
    session: AsyncSession, user_chat_id: int
) -> Union[User, None]:
    """Returns user by the given session and user chat id."""
    return await session.scalar(
        select(User).where(User.chat_id == user_chat_id)
    )


async def create_user_by_(telegram_user: TelegramUser, **fields) -> User:
    """Creates user in database by the given telegram user."""
    return await add_commit_and_refresh(
        User(
            chat_id=telegram_user.id,
            username=telegram_user.username,
            full_name=telegram_user.full_name,
            weather_provider=fields.pop("weather_provider", "meteoprog"),
            **fields,
            created=func.now(),
        )
    )


async def get_user_by_(user_chat_id: int) -> Union[User, None]:
    """Returns user by the given user chat id."""
    if user_chat_id in users_cache:
        return users_cache[user_chat_id]

    async with LocalSession() as session:
        user = await _get_user_by_(session, user_chat_id)
        if user is not None:
            users_cache[user_chat_id] = user
    return user


async def get_user_locale_by_(user_chat_id: int) -> Union[str, None]:
    """Returns user language code by the given user chat id."""
    user = await get_user_by_(user_chat_id)
    return user.locale if user else None


async def get_users(
    condition: Optional[bool] = User.chat_id > 0,
) -> List[User]:
    """Returns all users."""
    async with LocalSession() as session:
        return list(await session.scalars(select(User).where(condition)))


async def get_users_count(
    condition: Optional[bool] = User.chat_id > 0,
) -> int:
    """Returns the count of all users."""
    async with LocalSession() as session:
        return await session.scalar(
            select(func.count()).select_from(User).where(condition)
        )


async def update_user_with_(user_chat_id: int, **fields) -> None:
    """Updates the user by the given user chat id with the given fields."""
    async with LocalSession() as session:
        await session.execute(
            update(User).where(User.chat_id == user_chat_id).values(**fields)
        )
        await session.commit()

    if user_chat_id in users_cache:
        for field, value in fields.items():
            setattr(users_cache[user_chat_id], field, value)


async def delete_user_with_(user_chat_id: int) -> None:
    """Deletes user with the given user chat id
    (with the user's mailing and search logs)."""
    async with LocalSession() as session:
        # * Children first: works without ON DELETE CASCADE too
        for model, column in (
            (SearchLog, SearchLog.user_id),
            (Mailing, Mailing.id_user_id),
            (User, User.chat_id),
        ):
            await session.execute(delete(model).where(column == user_chat_id))
        await session.commit()

    users_cache.pop(user_chat_id, None)
    mailings_cache.pop(user_chat_id, None)


async def move_user_to_(new_chat_id: int, old_chat_id: int) -> bool:
    """Moves the user (a group upgraded to a supergroup) to the new chat id
    with the mailing and search logs (ON UPDATE CASCADE).
    If the new chat is already a user, the old one is deleted.
    Returns True if the old user was moved."""
    async with LocalSession() as session:
        old_user = await _get_user_by_(session, old_chat_id)
        new_user = await _get_user_by_(session, new_chat_id)
    if old_user is None:
        return False
    if new_user is not None:
        await delete_user_with_(old_chat_id)
        return False

    async with LocalSession() as session:
        await session.execute(
            update(User)
            .where(User.chat_id == old_chat_id)
            .values(chat_id=new_chat_id)
        )
        await session.commit()

    users_cache.pop(old_chat_id, None)
    mailings_cache.pop(old_chat_id, None)
    return True
