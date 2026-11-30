"""Groups / channels commands, inline query, admin commands, profile."""
import asyncio
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from tg import Harness, T  # noqa: E402
from aiogram import types as tt  # noqa: E402

FAIL = []


def check(name, cond, info=""):
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else f"  -> {info}"))
    if not cond:
        FAIL.append(name)


def errors_sent():
    return [t for t in T.texts() if t and ("Exception" in t or "Виникла помилка" in t or "error occurred" in t.lower())]


async def main():
    h = Harness()
    await h.start()
    G = -500  # a new group
    U = 30
    await h.send(U, "/start")
    await h.press(U, "btn_start_lang_ua")

    T.clear()
    await h.send(U, "/help@test_bot", chat_id=G)
    check("group /help", any(t and "test_bot" in t and "parsing" not in t and "meteoprog" in t for t in T.texts(G)), T.texts(G))

    T.clear()
    await h.send(U, "/moon@test_bot 01.01.2026", chat_id=G)  # cached date
    check("group /moon", len(T.texts(G)) >= 2 and not errors_sent(), T.texts())

    T.clear()
    await h.send(U, "/weather@test_bot ua meteoprog київ тиждень", chat_id=G)
    check("group /weather with args", any(t and "<b>" in t for t in T.texts(G)) and "SendPhoto" in T.names(),
          (T.texts(G), errors_sent()))

    T.clear()
    await h.send(U, "/weather@test_bot ua meteoprog київ", chat_id=G)
    check("group /weather wrong args -> error text", any(t and t.startswith("❌") for t in T.texts(G)), T.texts(G))

    T.clear()
    await h.send(U, "/mailing@test_bot ru meteoprog киев сегодня 9 t", chat_id=G)
    from utils.db.crud.mailing import get_mailing_by_, mailings_cache
    from utils.db.crud.user import get_user_by_, users_cache
    mailings_cache.clear(); users_cache.clear()
    m, g = await get_mailing_by_(G), await get_user_by_(G)
    check("group /mailing with args", m is not None and m.time_int == 9 and g.locale == "ru", (T.texts(G), errors_sent()))

    T.clear()
    await h.send(U, "/mailing@test_bot ru meteoprog киев сегодня 7 t", chat_id=G)
    check("group /mailing wrong time -> error text", any(t and t.startswith("❌") for t in T.texts(G)), T.texts(G))

    T.clear()
    await h.send(U, "/unsubscribe_mailing@test_bot", chat_id=G)
    mailings_cache.clear()
    check("group /unsubscribe_mailing", await get_mailing_by_(G) is None and not errors_sent(), errors_sent())

    T.clear()
    await h.send(U, "/unsubscribe_mailing@test_bot", chat_id=-777)  # never subscribed
    check("unsubscribe of unknown chat: no error", not errors_sent(), errors_sent())

    # inline
    T.clear()
    upd = tt.Update.model_validate(dict(update_id=next(T.upd), inline_query=dict(
        id="iq1", from_user=dict(id=U, is_bot=False, first_name="U"), query="ua meteoprog київ завтра", offset="")),
        context={"bot": h.bot})
    await h.run.dispatcher.feed_update(h.bot, upd)
    ans = [d for n, d in T.calls if n == "AnswerInlineQuery"]
    check("inline query answered with forecast", ans and "<b>" in ans[0]["results"][0]["input_message_content"]["message_text"], ans)

    T.clear()
    upd = tt.Update.model_validate(dict(update_id=next(T.upd), inline_query=dict(
        id="iq2", from_user=dict(id=U, is_bot=False, first_name="U"), query="xx meteoprog київ завтра", offset="")),
        context={"bot": h.bot})
    await h.run.dispatcher.feed_update(h.bot, upd)
    ans = [d for n, d in T.calls if n == "AnswerInlineQuery"]
    check("inline query wrong language -> error article", ans and ans[0]["results"][0]["title"].startswith("❌"), ans)

    # admin (ADMINS=1; user 1 exists in prodlike with search logs)
    T.clear()
    await h.send(1, "/user_search_logs 1")
    check("admin /user_search_logs", any(t and "Київ" in t for t in T.texts(1)), T.texts(1))
    T.clear()
    await h.send(1, "/user_search_logs 1 en")
    check("admin /user_search_logs with locale", any(t and "No search logs" in t for t in T.texts(1)), T.texts(1))
    T.clear()
    await h.send(1, "/user 2")
    check("admin /user", any(t and "Asia/Kolkata" in t for t in T.texts(1)), T.texts(1))
    T.clear()
    await h.send(1, "/amailing 1")
    check("admin /amailing", any(t and "9:00" in t for t in T.texts(1)), T.texts(1))

    # profile search history (user 30 searched nothing yet -> search then open)
    T.clear()
    from bot import i18n
    tr = lambda s: i18n.gettext(s, locale="ua")
    await h.send(U, tr("Weather forecast"))
    await h.send(U, "київ")
    await h.press(U, f"btn_period:{tr('Today').lower()}:")
    from utils.db.crud.search_log import get_last_search_cities_by_
    check("search log saved", await get_last_search_cities_by_(U, "ua") == ["Київ"], await get_last_search_cities_by_(U, "ua"))
    for cmd, expect in (("/users", "@"), ("/users_count", "👥"), ("/mailing_users", "@"), ("/mailing_users_count", "👥 "),
                        ("/all", "@"), ("/all_count", "👥"), ("/channels", "Chan"), ("/channels_count", "👥")):
        T.clear()
        await h.send(1, cmd)
        check(f"admin {cmd}", any(t and expect in t for t in T.texts(1)) and not errors_sent(), (T.texts(1), errors_sent()))
    T.clear()
    await h.send(1, "/mailing_users_count")
    check("mailing users count = 3 (prodlike)", "👥 3" in T.texts(1), T.texts(1))
    print("ERRORS SENT:", errors_sent()[:3])
    await h.stop()


asyncio.run(main())
print("\nRESULT:", "FAILED " + ", ".join(FAIL) if FAIL else "ALL OK")
sys.exit(1 if FAIL else 0)
