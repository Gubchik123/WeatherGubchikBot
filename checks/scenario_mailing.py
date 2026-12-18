"""Mailing job: who gets it when, grouping, blocked users, /mailing args.

Run on a fresh copy of weather_prodlike:
user 1 ua Europe/Kyiv 9:00 today Kyiv (has search logs),
user 2 en Asia/Kolkata 6:00 week London (mute, provider meteofor),
user -100 ru UTC 21:00 today Kyiv (group).
"""
import asyncio
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))
from tg import Harness, T  # noqa: E402

FAIL = []


def check(name, cond, info=""):
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else f"  -> {info}"))
    if not cond:
        FAIL.append(name)


def recipients():
    return sorted({d["chat_id"] for n, d in T.calls if n == "SendMessage"})


async def main():
    h = Harness()
    await h.start()
    from pytz import utc
    from utils import scheduler as sch
    from utils.db.crud.user import (
        get_user_by_, update_user_with_, users_cache, create_user_by_,
    )
    from utils.db.crud.mailing import (
        get_mailing_by_, create_mailing_for_, mailings_cache,
    )
    from utils.mock_user import MockUser
    import utils.weather.meteoprog as mpkg

    await update_user_with_(2, weather_provider="meteoprog")

    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 7, 0, tzinfo=utc))
    texts = [d["text"] for n, d in T.calls if n == "SendMessage" and d["chat_id"] == 1]
    check("09:00 Kyiv (07:00 UTC) -> user 1 only", recipients() == [1], recipients())
    check("user 1 got 📨 + forecast", len(texts) == 2 and texts[0] == "📨" and "<b>" in texts[1], texts)
    check("alert mode (not muted)", all(not d.get("disable_notification") for n, d in T.calls if n == "SendMessage"), "")

    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 7, 15, tzinfo=utc))
    check("07:15 UTC -> nobody (no duplicate)", recipients() == [], recipients())

    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 0, 30, tzinfo=utc))
    check("Kolkata 06:00 (00:30 UTC) -> user 2", recipients() == [2], recipients())
    check("user 2 muted", all(d.get("disable_notification") is True for n, d in T.calls if n == "SendMessage"), "")
    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 0, 0, tzinfo=utc))
    check("00:00 UTC -> nobody", recipients() == [], recipients())

    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 21, 0, tzinfo=utc))
    g = [d["text"] for n, d in T.calls if n == "SendMessage" and d["chat_id"] == -100]
    check("group 21:00 UTC with @bot suffix", len(g) == 2 and g[1].endswith("@test_bot"), g[-1][-40:] if g else g)

    T.clear()
    await sch.send_mailings(datetime(2026, 7, 1, 6, 0, tzinfo=utc))
    check("summer time: Kyiv 09:00 = 06:00 UTC -> user 1", recipients() == [1], recipients())

    # grouping: user 1 and user 5 with the same forecast -> parsed once
    await create_user_by_(MockUser(id=5, username="u5", full_name="U5"), locale="ua", timezone="Europe/Kyiv")
    await create_mailing_for_(5, {"city": "Kyiv", "time": "", "type": "weather", "mute": False,
                            "city_title": "Київ", "time_int": 9, "time_title": "сьогодні"})
    orig = mpkg.get_information_about_weather_by_
    calls = {"n": 0}

    def counting(data):
        calls["n"] += 1
        return orig(data)

    mpkg.get_information_about_weather_by_ = counting
    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 7, 0, tzinfo=utc))
    mpkg.get_information_about_weather_by_ = orig
    check("same forecast parsed once for 2 users", calls["n"] == 1 and recipients() == [1, 5], (calls, recipients()))

    # blocked user with search logs -> deleted together with children
    T.blocked.add(1)
    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 7, 0, tzinfo=utc))
    T.blocked.clear()
    users_cache.clear()
    check("blocked user deleted (had search logs + mailing)", await get_user_by_(1) is None, await get_user_by_(1))
    check("other user of the group still got it", 5 in recipients(), recipients())

    # parsing error -> admins once, users a short message
    def boom(data):
        raise ValueError("layout changed")

    mpkg.get_information_about_weather_by_ = boom
    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 7, 0, tzinfo=utc))
    mpkg.get_information_about_weather_by_ = orig
    adm = [d for n, d in T.calls if n == "SendMessage" and d["chat_id"] == 1]  # ADMINS=1
    usr = [d["text"] for n, d in T.calls if n == "SendMessage" and d["chat_id"] == 5]
    check("parse error -> 1 admin message, user a short one", len(adm) == 1 and len(usr) == 1, (len(adm), usr))

    # /mailing with arguments twice keeps the user and their settings
    U = 20
    await h.send(U, "/start")
    await h.press(U, "btn_start_lang_ru")
    await update_user_with_(U, timezone="Asia/Tokyo", hourly=True)
    await h.send(U, "/mailing ua meteoprog київ тиждень 9 t")
    await h.send(U, "/mailing ua meteoprog львів сьогодні 12 f")
    users_cache.clear()
    mailings_cache.clear()
    u, m = await get_user_by_(U), await get_mailing_by_(U)
    check("/mailing twice keeps user settings", u is not None and (u.timezone, u.hourly, u.locale) == ("Asia/Tokyo", True, "ru"),
          u and (u.timezone, u.hourly, u.locale))
    check("/mailing twice updated the mailing", m is not None and m.time_int == 12 and not m.mute and m.city == "Львів",
          m and (m.time_int, m.mute, m.city))

    # timezone change -> picked by the next run, no rescheduling
    await h.press(U, "timezone:Europe:Kyiv")
    users_cache.clear()
    check("timezone changed", (await get_user_by_(U)).timezone == "Europe/Kyiv")
    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 10, 0, tzinfo=utc))  # 12:00 Kyiv
    check("after tz change: sent at 12:00 Kyiv", U in recipients(), recipients())

    # time change via mailing menu
    await h.press(U, "btn_mailing_time_int")
    await h.press(U, "btn_mailing_time_int:15")
    mailings_cache.clear()
    check("time changed to 15", (await get_mailing_by_(U)).time_int == 15, (await get_mailing_by_(U)).time_int)

    await h.press(U, "btn_mailing_unsubscribe_confirm")
    mailings_cache.clear()
    check("unsubscribed", await get_mailing_by_(U) is None)
    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 13, 0, tzinfo=utc))
    check("unsubscribed gets nothing", U not in recipients(), recipients())

    # group upgraded to a supergroup -> moved to the new id, sent there
    from utils.db.crud.user import move_user_to_
    T.migrated[-100] = -1001
    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 21, 0, tzinfo=utc))
    T.migrated.clear()
    users_cache.clear()
    mailings_cache.clear()
    g = [d["text"] for n, d in T.calls if n == "SendMessage" and d["chat_id"] == -1001]
    check("migrated group got 📨 + forecast at the new id", len(g) == 2 and g[0] == "📨", g)
    check("migrated group moved with its mailing",
          await get_user_by_(-100) is None and await get_mailing_by_(-1001) is not None,
          (await get_user_by_(-100), await get_mailing_by_(-1001)))
    check("no admin message about the migration", 1 not in recipients(), recipients())

    from sqlalchemy import select, func
    from utils.db.db import LocalSession
    from utils.db.models import SearchLog
    async with LocalSession() as session:
        await session.merge(SearchLog(city="Kyiv", locale="ru", user_id=-1001))
        await session.commit()
    check("search logs follow the move (ON UPDATE CASCADE)", await move_user_to_(-1002, -1001) is True)
    async with LocalSession() as session:
        logs = await session.scalar(select(func.count()).select_from(SearchLog).where(SearchLog.user_id == -1002))
    check("search log now at the new id", logs == 1, logs)
    await move_user_to_(-1001, -1002)

    # new id already a user -> the old one is deleted
    for cid in (-200, -2001):
        await create_user_by_(MockUser(id=cid, username=None, full_name=None))
    check("move to an existing user -> False", await move_user_to_(-2001, -200) is False)
    users_cache.clear()
    check("old user deleted, new kept", await get_user_by_(-200) is None and await get_user_by_(-2001) is not None)

    # service message about the migration -> moved
    from aiogram import types as tt
    await create_user_by_(MockUser(id=-300, username=None, full_name=None))
    upd = tt.Update.model_validate(dict(update_id=next(T.upd), message=dict(
        message_id=next(T.ids), date=0, chat=dict(id=-300, type="group", title="G"),
        from_user=dict(id=7, is_bot=False, first_name="U7"), migrate_to_chat_id=-3001)),
        context={"bot": h.bot})
    await h.run.dispatcher.feed_update(h.bot, upd)
    users_cache.clear()
    check("migrate_to_chat_id message moves the group",
          await get_user_by_(-300) is None and await get_user_by_(-3001) is not None)

    # chat not found -> deleted, admins not bothered
    T.gone.add(-1001)
    T.clear()
    await sch.send_mailings(datetime(2026, 11, 28, 21, 0, tzinfo=utc))
    T.gone.clear()
    users_cache.clear()
    check("chat not found -> deleted", await get_user_by_(-1001) is None)
    check("no admin message about chat not found", 1 not in recipients(), recipients())

    jobs = h.run.scheduler.get_jobs()
    check("one in-memory mailing job", len(jobs) == 1 and jobs[0].id == "mailings", jobs)
    await h.stop()


asyncio.run(main())
print("\nRESULT:", "FAILED " + ", ".join(FAIL) if FAIL else "ALL OK")
sys.exit(1 if FAIL else 0)
