import asyncio
import logging
from html import escape
from datetime import datetime
from itertools import groupby
from typing import List, Optional, Tuple

from pytz import UnknownTimeZoneError, timezone as tz, utc
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramMigrateToChat,
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from bot import bot, i18n
from data.config import DEFAULT_TIMEZONE

from .admins import send_to_admins
from .error import get_user_error_message
from .db.models import Mailing, User
from .db.crud.user import delete_user_with_, move_user_to_
from .db.crud.mailing import get_mailings_with_users
from .weather import get_weather_provider_module_by_


# * Every 15 minutes: some time zones are shifted by 30 or 45 minutes
MAILING_JOB_MINUTES = "0,15,30,45"
# Pause between messages to stay within Telegram limits (~30 per second)
SEND_DELAY = 0.05

MailingRow = Tuple[Mailing, User]


def get_scheduler() -> AsyncIOScheduler:
    """Returns the in-memory scheduler with the mailing job."""
    scheduler = AsyncIOScheduler(
        job_defaults={"misfire_grace_time": 10 * 60},  # 10 minutes
        timezone=utc,
    )
    scheduler.add_job(
        send_mailings,
        trigger="cron",
        minute=MAILING_JOB_MINUTES,
        id="mailings",
        max_instances=1,
        coalesce=True,
    )
    return scheduler


async def send_mailings(now: Optional[datetime] = None) -> None:
    """Sends the mailing to everyone whose local mailing time is now."""
    now = now or datetime.now(utc)
    rows = [
        row
        for row in await get_mailings_with_users()
        if _is_time_for_(row, now)
    ]
    if not rows:
        return
    logging.info(f"Sending {len(rows)} mailing(s)")

    rows.sort(key=_get_forecast_key_of_)
    for _key, group in groupby(rows, key=_get_forecast_key_of_):
        group = list(group)
        try:
            await _send_mailing_group(group)
        except Exception as error:  # * one group must not stop the others
            logging.exception(error)
            await _send_to_admins_safely(
                f"❗️ <b>Exception {type(error).__name__} in daily mailing</b> "
                f"for <code>{group[0][1].chat_id}</code> and others"
                f"\n\n{escape(str(error)[:1000])}"
            )


def _is_time_for_(row: MailingRow, now: datetime) -> bool:
    """Checks if it's the mailing hour (within 15 minutes)
    in the user's time zone."""
    mailing, user = row
    try:
        local_now = now.astimezone(tz(user.timezone or DEFAULT_TIMEZONE))
    except UnknownTimeZoneError:
        logging.error(f"Unknown time zone {user.timezone!r} of {user.chat_id}")
        return False
    return local_now.hour == mailing.time_int and local_now.minute < 15


def _get_forecast_key_of_(row: MailingRow) -> tuple:
    """Returns the key of the same forecast (parsed once for the group)."""
    mailing, user = row
    return (
        mailing.weather_provider_info_id,
        user.weather_provider,
        user.locale,
        bool(user.hourly),
        mailing.time_title,
    )


async def _send_mailing_group(rows: List[MailingRow]) -> None:
    """Parses the forecast once and sends it to every user of the group."""
    mailing, user = rows[0]
    info = mailing.weather_provider_info
    module = get_weather_provider_module_by_(user.weather_provider)
    try:
        with i18n.context(), i18n.use_locale(user.locale):
            weather_text = module.get_information_about_weather_by_(
                data={
                    "time_title": mailing.time_title,
                    "city": info.city,
                    "time": info.time,
                    "type": info.type,
                    "lang_code": user.locale,
                    "hourly": user.hourly,
                }
            )
    except Exception as error:
        await _notify_about_group_error(rows, error)
        return

    bot_me = await bot.me()
    for mailing, user in rows:
        suffix = f"@{bot_me.username}" if user.chat_id < 0 else ""
        await _send_to_(user, mailing, ["📨", weather_text + suffix])
        await asyncio.sleep(SEND_DELAY)


async def _notify_about_group_error(
    rows: List[MailingRow], error: Exception
) -> None:
    """Tells the group users and the admins (once) about the parsing error."""
    mailing, user = rows[0]
    info = mailing.weather_provider_info
    logging.exception(error)
    await _send_to_admins_safely(
        f"❗️ <b>Exception {type(error).__name__} in daily mailing</b> "
        f"for {len(rows)} user(s), e.g. <code>{user.chat_id}</code>\n\n"
        + escape(f"{info.city} / {info.time!r} / {info.type} / {user.locale}")
        + f"\n\n{escape(str(error)[:1000])}"
    )
    for mailing, user in rows:
        with i18n.context(), i18n.use_locale(user.locale):
            # Without the last paragraph about /start (it's not a dialog)
            paragraphs = get_user_error_message().split("\n\n")
            text = "\n\n".join(paragraphs[:-1])
        await _send_to_(user, mailing, [text])
        await asyncio.sleep(SEND_DELAY)


async def _send_to_(user: User, mailing: Mailing, texts: List[str]) -> None:
    """Sends the mailing texts to the user
    (deletes the user who blocked the bot or whose chat is gone,
    moves a group upgraded to a supergroup to its new chat id)."""
    chat_id = user.chat_id
    try:
        try:
            await _send_texts_to_(chat_id, texts, mailing.mute)
        except TelegramMigrateToChat as error:
            chat_id = error.migrate_to_chat_id
            logging.info(f"{user.chat_id} migrated to {chat_id}, moving")
            # * Sent anyway: the chat may be moved already (service message)
            await move_user_to_(chat_id, user.chat_id)
            await _send_texts_to_(chat_id, texts, mailing.mute)
    except TelegramForbiddenError:
        logging.info(f"{chat_id} blocked the bot, deleting")
        await delete_user_with_(chat_id)
    except TelegramBadRequest as error:
        if not _is_chat_not_found(error):
            await _notify_admins_about_sending_error(chat_id, error)
            return
        logging.info(f"{chat_id} chat not found, deleting")
        await delete_user_with_(chat_id)
    except Exception as error:
        await _notify_admins_about_sending_error(chat_id, error)


async def _send_texts_to_(chat_id: int, texts: List[str], mute: bool) -> None:
    """Sends the texts to the chat."""
    for text in texts:
        await bot.send_message(chat_id, text, disable_notification=mute)


def _is_chat_not_found(error: TelegramBadRequest) -> bool:
    """Checks if the chat is gone (deleted or the bot was removed)."""
    return "chat not found" in error.message.lower()


async def _notify_admins_about_sending_error(
    chat_id: int, error: Exception
) -> None:
    """Logs the sending error and tells the admins about it."""
    logging.exception(error)
    await _send_to_admins_safely(
        f"❗️ <b>Exception {type(error).__name__} in daily mailing</b> "
        f"sending to <code>{chat_id}</code>"
        f"\n\n{escape(str(error)[:1000])}"
    )


async def _send_to_admins_safely(text: str) -> None:
    """Sends the text to the admins; a failure is only logged
    (the mailing must go on)."""
    try:
        await send_to_admins(text)
    except Exception as error:
        logging.exception(error)
