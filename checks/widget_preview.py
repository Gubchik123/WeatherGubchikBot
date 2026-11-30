"""Widget sizes and preview pages from the cached provider pages.

usage: python checks/widget_preview.py
Prints the size of every widget (limit: 4096 bytes after zlib level 9)
and writes checks/.cache/widgets/<case>.html — light and dark theme
side by side (360 px bubbles) to open in a browser. Only cached pages
(run checks/run.sh or parse_snapshot.py record first).
"""
import hashlib, html, json, os, sys, pathlib

HERE = pathlib.Path(__file__).parent
CACHE = HERE / ".cache" / "http"
OUT = HERE / ".cache" / "widgets"
sys.path.insert(0, os.environ.get("BOT_DIR") or str(HERE.parent / "bot"))
os.environ.setdefault("BOT_TOKEN", "123456:TEST_TOKEN_NOT_REAL")
os.environ.setdefault("ADMINS", "1")
os.environ.setdefault("DATABASE_URL", "postgresql://localhost:1/none")

import requests

class R:
    def __init__(s, status, text, url): s.status_code, s.text, s.url, s.ok = status, text, url, status < 400
    def json(s): return json.loads(s.text)

def fake_get(url, *a, **kw):
    f = CACHE / hashlib.sha1(url.strip().encode()).hexdigest()
    if not f.exists():
        raise RuntimeError(f"not cached: {url}")
    d = json.loads(f.read_text(encoding="utf-8")); return R(d["s"], d["t"], d["u"])

requests.get = fake_get

from bot import i18n  # noqa
from utils.weather.meteoprog import SelectedInfo as S, get_forecast_by_  # noqa
from utils.widgets import get_weather_widget_html_by_, get_widget_size, is_widget_size_ok  # noqa

CASES = [("now", S.now, {}), ("today", S.today, {}), ("tomorrow", S.tomorrow, {}),
         ("day7", S.tomorrow, dict(day_index=7)), ("today-hourly", S.today, dict(hourly=True)),
         ("week", S.week, {}), ("fortnight", S.fortnight, {})]
THEMES = {  # approximate Telegram themes
    "light": "--tg-theme-bg-color:#fff;--tg-theme-text-color:#000;--tg-theme-hint-color:#707579;"
             "--tg-theme-button-color:#3390ec;--tg-theme-button-text-color:#fff;"
             "--tg-theme-secondary-bg-color:#f4f4f5;--tg-theme-section-separator-color:#e7e7e7;background:#fff",
    "dark": "--tg-theme-bg-color:#212121;--tg-theme-text-color:#fff;--tg-theme-hint-color:#aaa;"
            "--tg-theme-button-color:#8774e1;--tg-theme-button-text-color:#fff;"
            "--tg-theme-secondary-bg-color:#181818;--tg-theme-section-separator-color:#303030;background:#212121",
}

def preview_of(widget_html):
    frames = "".join(
        '<iframe style="width:360px;height:600px;border:1px solid #888;border-radius:12px" srcdoc="'
        + html.escape(f'<html style="{style}"><body>{widget_html}</body></html>') + '"></iframe>'
        for style in THEMES.values())
    return f"<body style='margin:0;display:flex;gap:8px;background:#999'>{frames}</body>"

def main():
    slugs = json.loads((HERE / ".cache" / "slugs.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    biggest, too_big = {}, 0
    for key, slug in slugs.items():
        lang = key.split(":")[0]
        for name, time, extra in CASES:
            data = dict(time=time, time_title=name, type="review" if time == S.fortnight else "weather",
                        city=slug, city_title=slug, lang_code=lang, **extra)
            try:
                with i18n.context(), i18n.use_locale(lang):
                    widget_html = get_weather_widget_html_by_(get_forecast_by_(data))
            except Exception as e:
                print(f"{key:12} {name:13} ERROR {type(e).__name__}: {e}"); continue
            size, compressed = get_widget_size(widget_html)
            ok = is_widget_size_ok(widget_html)
            too_big += not ok
            print(f"{key:12} {name:13} html={size:6} zlib9={compressed:5} {'OK' if ok else 'TOO BIG'}")
            if compressed > biggest.get(name, (0,))[0]:
                biggest[name] = (compressed, widget_html)
    for name, (_, widget_html) in biggest.items():
        (OUT / f"{name}.html").write_text(preview_of(widget_html), encoding="utf-8")
    print(f"previews (the biggest of each case): {OUT}")
    sys.exit(1 if too_big else 0)

main()
