"""Basic user flows against the fake Telegram + temp DB. Prints a report, exit 1 on failure."""
import asyncio, os, sys, traceback
sys.path.insert(0, os.path.dirname(__file__))
from tg import Harness, T

FAIL = []
def check(name, cond, info=""):
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else f"  -> {info}"))
    if not cond: FAIL.append(name)

def errors_sent():
    return [t for t in T.texts() if t and ("Exception" in t or "error occurred" in t.lower() or "Виникла помилка" in t)]

async def main():
    h = Harness()
    from bot import i18n
    tr = lambda s, l="ua": i18n.gettext(s, locale=l)
    await h.start(); T.clear()
    U = 10
    # /start new user
    await h.send(U, "/start")
    check("start asks language", any("Choose language" in (t or "") for t in T.texts(U)), T.texts(U))
    await h.press(U, "btn_start_lang_ua"); 
    check("greeting + menu", any(tr("You are in the main menu.\nSelect further actions with the buttons below.") == t for t in T.texts(U)), T.texts(U)[-3:])
    # weather search flow
    T.clear()
    await h.send(U, tr("Weather forecast"))
    await h.send(U, "київ")
    check("period asked", any(t and t.startswith(tr("Select the forecast period")[:20]) for t in T.texts(U)), T.texts(U))
    await h.press(U, f"btn_period:{tr('Today').lower()}:")
    fc = [t for t in T.texts(U) if t and "<b>" in t]
    check("today forecast sent", bool(fc), T.texts(U))
    # week with graph
    T.clear()
    await h.send(U, tr("Weather forecast")); await h.send(U, "київ")
    await h.press(U, f"btn_period:{tr('Week').lower()}:6_10")
    check("week graph photo", "SendPhoto" in T.names(), T.names())
    # day index
    T.clear()
    await h.send(U, tr("Weather forecast")); await h.send(U, "київ"); await h.send(U, "3")
    check("day index forecast", any(t and "<b>" in t for t in T.texts(U)), T.texts(U))
    # /weather with args
    T.clear()
    await h.send(U, f"/weather ua meteoprog київ {tr('Week').lower()}")
    check("/weather with args", any(t and "<b>" in t for t in T.texts(U)) and not errors_sent(), T.texts())
    # inline query skipped (needs InlineQuery update) 
    # old button
    T.clear()
    await h.press(U, "btn_menu", age_seconds=600, msg_text="<b>x</b>")
    check("old button -> only markup removed", "EditMessageReplyMarkup" in T.names() and "EditMessageText" not in T.names(), T.names())
    T.clear()
    await h.press(U, "btn_menu", inaccessible=True)
    check("button of a deleted message -> only answered", T.names() == ["AnswerCallbackQuery"], T.names())
    # /moon
    T.clear()
    await h.send(U, "/moon 01.01.2026")
    check("/moon", len(T.texts(U)) >= 2 and not errors_sent(), T.texts())
    # mailing subscribe
    T.clear()
    await h.send(U, tr("Mailing"))
    await h.press(U, "btn_subscribe_mailing")
    await h.send(U, "київ")
    await h.press(U, f"btn_period:{tr('Today').lower()}:")
    await h.press(U, "btn_mailing_mute:yes")
    await h.press(U, "btn_mailing_time_int:9")
    from utils.db.crud.mailing import get_mailing_by_
    print("MAILING TEXTS:", T.texts(U))
    m = await get_mailing_by_(U)
    check("mailing created", m is not None and m.time_int == 9 and m.mute, m and m.__dict__)

    # retry city during mailing subscription keeps the subscription flow
    U2 = 11
    await h.send(U2, "/start"); await h.press(U2, "btn_start_lang_ua")
    await h.press(U2, "btn_subscribe_mailing")
    await h.send(U2, "одеса")   # several matches -> list with retry button
    st = await h.run.dispatcher.fsm.get_context(h.bot, U2, U2).get_state()
    await h.press(U2, "btn_retry_weather_city")
    st2 = await h.run.dispatcher.fsm.get_context(h.bot, U2, U2).get_state()
    check("retry in subscription -> MailingSubscription:city", st2 == "MailingSubscription:city", (st, st2))
    # provider down during city search -> provider message, not generic error
    import utils.weather.meteoprog.search as ms
    from utils.weather.request import WeatherProviderServerError
    orig = ms._get_response_json_by_
    async def down(*a, **k): raise WeatherProviderServerError("down")
    ms._get_response_json_by_ = down
    T.clear()
    await h.send(U, tr("Weather forecast")); await h.send(U, "харків")
    ms._get_response_json_by_ = orig
    check("provider down -> provider message", any(t and "недоступний" in t for t in T.texts(U)) and not any(t and "Виникла помилка" in t for t in T.texts(U)), T.texts(U))
    print("ERRORS SENT:", errors_sent()[:3])
    await h.stop()
    if hasattr(sys.modules.get("__main__"), "EXTRA"): pass

asyncio.run(main())
print("\nRESULT:", "FAILED " + ", ".join(FAIL) if FAIL else "ALL OK")
sys.exit(1 if FAIL else 0)
