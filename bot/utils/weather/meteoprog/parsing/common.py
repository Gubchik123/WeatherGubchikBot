"""Shared state and helpers of the meteoprog parsing."""
import re
from typing import Dict, List, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from ..selected_info import SelectedInfo
from ...forecast import Detail
from ...request import get_fragment_soup_by_


# ! Module-level state of the current request: read it before any await
INFO = SelectedInfo()

BASE_URL = "https://www.meteoprog.com"


def get_day_index() -> int:
    """For getting index of the selected day (0 - today, 1 - tomorrow, ...)"""
    if INFO.day_index is not None:
        return INFO.day_index
    return 0 if INFO.about_today else 1


def get_text_from_(tag: Tag) -> str:
    """For getting text from the given tag without extra whitespaces"""
    return " ".join(" ".join(tag.stripped_strings).split()).replace(" %", "%")


def get_fragment_soup_by_name_(
    soup: BeautifulSoup, name: str
) -> BeautifulSoup:
    """For getting soup of the lazy loaded page fragment by the given name"""
    element = soup.find(
        attrs={"data-rest-url": lambda url: url and f"/{name}/" in url}
    )
    if element is None:
        return BeautifulSoup("", "lxml")
    return get_fragment_soup_by_(
        urljoin(BASE_URL, element["data-rest-url"]), INFO.lang_code
    )


def get_weather_detail_icon_by_(element: Tag) -> str:
    """For getting emoji by the svg icon (<use href="#mp-icon-...">)"""
    use = element.find("use")
    icon_name = use.get("href", "").split("-")[-1] if use else ""
    if icon_name == "wind":
        return get_wind_icon_by_(element)
    return {
        "pop": "💧",
        "rainfall": "🌂",
        "pressure": "🌡️",
        "humidity": "💦",
        "uv": "📉",
        "geomagnetic": "🧲",
    }.get(icon_name, "")


WIND_ICONS = {
    0: "⬆️🌬️",
    45: "↗️🌬️",
    90: "➡️🌬️",
    135: "↘️🌬️",
    180: "⬇️🌬️",
    225: "↙️🌬️",
    270: "⬅️🌬️",
    315: "↖️🌬️",
}


def get_wind_icon_by_(element: Tag) -> str:
    """For getting wind emoji with direction by the arrow rotation
    (rotate-0 - arrow to the top, i.e. south wind)"""
    svg = element.find("svg")
    rotate_class = next(
        (c for c in (svg.get("class", []) if svg else []) if "rotate" in c),
        "",
    )
    degrees = re.search(r"\d+", rotate_class)
    if degrees is None:
        return "🌬️"
    return WIND_ICONS.get(int(degrees[0]) % 360, "🌬️")


def get_day_buttons_from_(soup: BeautifulSoup) -> List[Tag]:
    """For getting buttons of the days (title, date, icon, max and min temp)"""
    return soup.find_all(
        "button",
        attrs={"data-tab-target": lambda t: t and t.startswith("day-")},
    )


def get_day_panels_from_(
    soup: BeautifulSoup, indexes: List[int]
) -> Dict[int, Tag]:
    """For getting panels of the days by the given indexes.
    Only today and tomorrow are on the page,
    others are loaded from the fragment."""
    panels: Dict[int, Tag] = {}
    fragment: Optional[BeautifulSoup] = None

    for index in indexes:
        panel = soup.find(attrs={"data-tab-panel": f"day-{index}"})
        if panel is None:
            continue
        slot = panel.find(attrs={"data-rest-slot": True})
        if slot is not None:
            if fragment is None:
                fragment = get_fragment_soup_by_name_(
                    soup, "weatherdaybydayslider"
                )
            panel = fragment.find(
                attrs={"data-rest-part": slot["data-rest-slot"]}
            )
        if panel is not None:
            panels[index] = panel
    return panels


def get_times_of_day_from_(panel: Tag) -> List[Tag]:
    """For getting blocks of night, morning, day and evening"""
    return panel.find("div", class_="grid").find_all("div", recursive=False)


def get_weather_details_by_(time_of_day: Tag) -> List[Detail]:
    """For getting weather details on the given time of day"""
    return [
        Detail(
            label=info.get("title"),
            value=get_text_from_(info),
            icon=get_weather_detail_icon_by_(info),
        )
        for info in time_of_day.find("ul").find_all("li")
    ]
