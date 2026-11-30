"""Widget prototype (admins only): /widget, /widget_check, widget_query."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from tg import Harness, T  # noqa: E402

FAIL = []


def check(name, cond, info=""):
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else f"  -> {info}"))
    if not cond:
        FAIL.append(name)


def widgets():
    return [d for n, d in T.calls if n == "SendWidget"]


async def main():
    h = Harness()
    await h.start()
    A, U = 1, 40  # admin (ADMINS=1), a user
    for uid in (A, U):
        await h.send(uid, "/start")
        await h.press(uid, "btn_start_lang_ua")

    from utils.widgets import get_widget_size
    for args in ("київ завтра", "київ сьогодні hourly", "київ зараз", "київ тиждень", "київ fortnight"):
        T.clear()
        await h.send(A, f"/widget ua meteoprog {args}")
        w = widgets()
        ok = len(w) == 1 and w[0].get("caption") and get_widget_size(w[0]["html"])[1] <= 4096
        check(f"/widget {args}", ok and any("Widget size" in (t or "") for t in T.texts(A)), T.texts(A))

    T.clear()
    await h.send(A, "/widget")
    check("/widget without args -> usage", not widgets() and any("Usage" in (t or "") for t in T.texts(A)), T.texts(A))

    T.clear()
    await h.send(U, "/widget ua meteoprog київ завтра")
    check("/widget not for users", not widgets(), T.names())

    T.clear()
    await h.send(A, "/widget_check")
    check("/widget_check", len(widgets()) == 1 and widgets()[0].get("allow_queries"), T.calls)

    T.clear()
    await h.widget_query(A, "ping")
    answers = [d for n, d in T.calls if n == "AnswerWidgetQuery"]
    check("widget_query -> answer", len(answers) == 1 and answers[0]["data"].startswith("pong ping"), T.calls)

    T.clear()
    await h.widget_query(U, "ping")
    check("widget_query of a user -> no answer", not any(n == "AnswerWidgetQuery" for n, _ in T.calls), T.calls)

    await h.stop()
    print("RESULT:", "ALL OK" if not FAIL else f"{len(FAIL)} FAILED: {FAIL}")
    sys.exit(1 if FAIL else 0)


asyncio.run(main())
