"""HTML widgets (Bot API 10.4) of the weather forecast — prototype.

The forecast data is embedded as JSON and the widget JS draws it:
tabs switch locally on a tap (no requests to the bot, no network).
Limits: 32 KB of HTML and 4 KB after zlib level 9 (see get_widget_size).
Widgets work in production only in the private chat with the bot.
"""
import json
import zlib
from html import escape
from typing import List, Tuple

from utils.weather.forecast import (
    Detail,
    NowForecast,
    DayForecast,
    HourlyForecast,
    ManyDaysForecast,
)


MAX_HTML_SIZE = 32768
MAX_COMPRESSED_SIZE = 4096

# Theme colors and the text size come from Telegram (--tg-* variables)
_STYLE = (
    "<style>"
    "body{margin:0;font:15px/1.35 system-ui,sans-serif;"
    "color:var(--tg-theme-text-color)}"
    ".w{padding:8px 12px}"
    "h1{font-size:15px;margin:0}"
    ".h{color:var(--tg-theme-hint-color);font-size:13px}"
    ".t{display:flex;gap:4px;margin:8px 0}"
    ".t div{flex:1;text-align:center;border-radius:8px;padding:5px 0;"
    "font-size:13px;background:var(--tg-theme-secondary-bg-color)}"
    ".t .a{background:var(--tg-theme-button-color);"
    "color:var(--tg-theme-button-text-color)}"
    ".b{font-size:30px;font-weight:600}"
    ".g{display:grid;grid-template-columns:1fr 1fr;gap:3px 10px;"
    "font-size:13px;margin-top:6px}"
    ".r{display:flex;gap:8px;font-size:13px;padding:3px 0;"
    "border-top:1px solid var(--tg-theme-section-separator-color)}"
    "</style>"
)

# Shared JS: $ — element by id, tabs(...) — local tab switching,
# card(x) — weather of a period: [emoji, temp, feels like, text, details]
_SCRIPT = (
    "const $=i=>document.getElementById(i);"
    "function tabs(names,sel,draw){const t=$('t');"
    "names.forEach((n,i)=>{const b=document.createElement('div');"
    "b.innerHTML=n;b.addEventListener('click',()=>go(i));t.append(b)});"
    "function go(i){[...t.children].forEach((b,j)=>"
    "b.className=j==i?'a':'');draw(i)}go(sel)}"
    "const det=x=>`<div class=g>${x.map(d=>"
    "`<div>${d[0]} ${d[1]}: <b>${d[2]}</b></div>`).join('')}</div>`;"
    "const card=x=>`<div class=b>${x[0]} ${x[1]}</div>"
    "<div class=h>${x[2]}</div><div>${x[3]}</div>${det(x[4])}`;"
)


def get_widget_size(html: str) -> Tuple[int, int]:
    """Returns the size of the widget HTML and its compressed size
    (as the Telegram server counts it)."""
    data = html.encode("utf-8")
    return len(data), len(zlib.compress(data, 9))


def is_widget_size_ok(html: str) -> bool:
    """Checks if the widget HTML fits the Telegram limits."""
    size, compressed_size = get_widget_size(html)
    return size <= MAX_HTML_SIZE and compressed_size <= MAX_COMPRESSED_SIZE


def get_now_widget_html(forecast: NowForecast) -> str:
    """Returns the widget of the weather right now."""
    data = [
        forecast.emoji,
        forecast.temperature,
        forecast.feels_like,
        forecast.description,
        _get_details_data(forecast.details),
    ]
    return _get_widget_html(
        forecast.title, "", data, "$('p').innerHTML=card(D);"
    )


def get_day_widget_html(forecast: DayForecast) -> str:
    """Returns the widget of one day with tabs by the time of day."""
    data = [
        [
            part.title,
            [
                part.emoji,
                part.temperature,
                part.feels_like,
                part.description,
                _get_details_data(part.details),
            ],
        ]
        for part in forecast.times_of_day
    ]
    astro = " · ".join(f"{a.label}: {a.value}" for a in forecast.astro)
    selected = min(2, len(data) - 1)  # * The afternoon by default
    return _get_widget_html(
        forecast.title,
        astro,
        data,
        f"tabs(D.map(x=>x[0]),{selected},i=>$('p').innerHTML=card(D[i][1]));",
        with_tabs=True,
    )


def get_hourly_widget_html(forecast: HourlyForecast) -> str:
    """Returns the widget of the hourly weather with tabs by 6 hours
    (nothing scrolls inside a widget)."""
    data = [
        [
            hour.time,
            hour.emoji,
            hour.temperature,
            hour.description,
            [f"{d.icon} {d.value}".strip() for d in hour.details],
        ]
        for hour in forecast.hours
    ]
    groups = [data[i : i + 6] for i in range(0, len(data), 6)]
    return _get_widget_html(
        forecast.title,
        forecast.day_title,
        groups,
        "tabs(D.map(g=>g[0][0]+'–'+g[g.length-1][0]),0,i=>"
        "$('p').innerHTML=D[i].map(h=>`<div class=r><b>${h[0]}</b>"
        "<span>${h[1]} <b>${h[2]}</b></span>"
        "<span>${h[3]}<br><span class=h>${h[4].join(' · ')}</span>"
        "</span></div>`).join(''));",
        with_tabs=True,
    )


def get_many_days_widget_html(forecast: ManyDaysForecast) -> str:
    """Returns the widget of many days: an SVG graph of max / min
    temperatures, a tap on a day shows its weather below."""
    data = [
        [
            day.day_title,
            day.day_date,
            day.emoji,
            day.temperature_max,
            day.temperature_min,
            day.description,
            _get_details_data(day.details or []),
        ]
        for day in forecast.days
    ]
    temps = [
        list(forecast.max_temps.values()),
        list(forecast.min_temps.values()),
    ]
    return _get_widget_html(
        forecast.title,
        "",
        {"d": data, "m": temps} if data else None,
        _GRAPH_SCRIPT,
        body='<svg id="s" width="100%" viewBox="0 0 320 130"></svg>',
    )


# Columns of days: tap → the day below; max — warm line, min — cold one
_GRAPH_SCRIPT = (
    "const [mx,mn]=D.m,n=D.d.length,W=320/n,"
    "hi=Math.max(...mx),lo=Math.min(...mn),k=80/Math.max(hi-lo,1),"
    "y=v=>20+(hi-v)*k,X=i=>W*i+W/2,s=$('s');"
    "const pl=(a,c,o)=>`<polyline points=\"${a.map((v,i)=>X(i)+','+y(v))"
    ".join(' ')}\" fill=none stroke=${c} stroke-width=2 />`"
    "+a.map((v,i)=>`<text x=${X(i)} y=${y(v)+o} "
    "font-size=9 text-anchor=middle fill=currentColor>${v}</text>`).join('');"
    "function draw(i){s.innerHTML=`<rect x=${W*i} y=0 width=${W} "
    "height=130 rx=4 style=fill:var(--tg-theme-secondary-bg-color) />`"
    "+pl(mx,'#f97316',-5)+pl(mn,'#3b82f6',13)+D.d.map((d,j)=>"
    "`<text x=${X(j)} y=127 font-size=9 text-anchor=middle "
    "fill=currentColor>${d[1].split(' ')[0]}</text>`).join('');"
    "const d=D.d[i];$('p').innerHTML=`<b>${d[0]}, ${d[1]}</b>"
    "<div class=b>${d[2]} ${d[3]} <span class=h>/ ${d[4]}</span></div>"
    "<div>${d[5]}</div>${det(d[6])}`}"
    "s.addEventListener('click',e=>{const r=s.getBoundingClientRect();"
    "draw(Math.min(n-1,Math.floor((e.clientX-r.left)/r.width*n)))});"
    "draw(0);"
)


def _get_details_data(details: List[Detail]) -> List[List[str]]:
    """Returns the details as short lists: [icon, label, value]."""
    return [[d.icon, d.label, d.value] for d in details]


def _get_widget_html(
    title: str,
    subtitle: str,
    data,
    script: str,
    body: str = "",
    with_tabs: bool = False,
) -> str:
    """Returns the widget HTML: title, tabs (#t), the body, the panel (#p)
    filled by the script from the data (D)."""
    if not data:  # * The widget JS can't draw nothing (broken parsing)
        raise ValueError(f"No forecast data for the widget: {title!r}")
    data_json = json.dumps(
        _escape_strings_in_(data), ensure_ascii=False, separators=(",", ":")
    ).replace("</", "<\\/")
    return (
        f"{_STYLE}<div class=w><h1>{escape(title)}</h1>"
        + (f"<div class=h>{escape(subtitle)}</div>" if subtitle else "")
        + ("<div class=t id=t></div>" if with_tabs else "")
        + f"{body}<div id=p></div></div>"
        + f"<script>const D={data_json};{_SCRIPT}{script}</script>"
    )


def _escape_strings_in_(value):
    """Escapes HTML in all strings (the widget JS puts them as HTML)."""
    if isinstance(value, str):
        return escape(value)
    if isinstance(value, list):
        return [_escape_strings_in_(item) for item in value]
    if isinstance(value, dict):
        return {key: _escape_strings_in_(item) for key, item in value.items()}
    return value
