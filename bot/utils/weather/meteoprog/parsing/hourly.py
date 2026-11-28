"""Hourly weather of today and the next days."""
from typing import List, Tuple

from bs4 import BeautifulSoup, Tag

from ...emoji import get_weather_emoji_by_
from ...forecast import Detail, HourForecast, HourlyForecast
from ...request import get_soup_by_
from .common import (
    INFO,
    get_day_index,
    get_text_from_,
    get_wind_icon_by_,
    get_fragment_soup_by_name_,
)


def get_hourly_forecast() -> HourlyForecast:
    """For getting hourly weather forecast for the selected day."""
    soup = get_soup_by_(INFO.generated_url, INFO.lang_code)
    day_title, table = _get_hourly_day_title_and_table_from_(soup)
    return HourlyForecast(
        title=get_hourly_title(soup),
        day_title=day_title,
        hours=_get_hours_from_(table),
    )


def get_hourly_title(soup: BeautifulSoup) -> str:
    """For getting title for hourly forecast."""
    hourly = soup.find("article", id="hourly")
    title_tag = hourly.find("h2") if hourly else soup.find("h1")
    return (
        get_text_from_(title_tag)
        .replace(", meteograms", "")
        .replace(" та метеограми", "")
        .replace(" и метеограммы", "")
    )


def _get_hourly_day_title_and_table_from_(
    soup: BeautifulSoup,
) -> Tuple[str, Tag]:
    """For getting day title and hourly table of the selected day.
    Only today is on the page, next days are loaded from the fragment."""
    index = get_day_index()
    panel = soup.find(attrs={"data-tab-panel": "hourly"})
    day_titles: List[Tag] = panel.find_all("h3") if panel else []

    if index >= len(day_titles):
        fragment = get_fragment_soup_by_name_(soup, "meteogramshourlydetails")
        days = fragment.find(attrs={"data-rest-part": "days"}) or fragment
        day_titles += days.find_all("h3")

    h3 = day_titles[index]
    day = h3.find_next_sibling("span")
    day_title = get_text_from_(h3)
    if day:
        day_title += f" ({get_text_from_(day)})"
    return day_title, h3.find_next("table")


def _get_hours_from_(table: Tag) -> List[HourForecast]:
    """Parse hourly weather data from the hourly table."""
    headers = [th.text.strip() for th in table.find_all("th")]
    return [
        _get_hour_from_(cols, headers)
        for cols in (row.find_all("td") for row in table.find_all("tr"))
        if len(cols) >= 7
    ]


def _get_hour_from_(cols: List[Tag], headers: List[str]) -> HourForecast:
    """For getting the weather of one hour (one table row)."""
    temp_icon = cols[1].find("i", title=True)
    description = temp_icon["title"].strip() if temp_icon else ""
    emoji = (
        get_weather_emoji_by_(description, INFO.lang_code)
        if temp_icon
        else ""
    )
    # Wind direction from the title and the arrow rotation
    wind_direction = cols[6].find("span", title=True)
    wind_description, wind_icon = "", "🌬️"
    if wind_direction:
        wind_description = f", {wind_direction['title'].strip()}"
        wind_icon = get_wind_icon_by_(wind_direction)

    text = [get_text_from_(col) for col in cols]
    return HourForecast(
        time=text[0],
        temperature=text[1],
        emoji=emoji,
        description=description,
        details=[
            Detail(headers[2], f"{text[2]} ({text[3]})", "💧"),
            Detail(headers[4], text[4], "🌡️"),
            Detail(headers[5], text[5], "💦"),
            Detail(f"{headers[6]}{wind_description}", text[6], wind_icon),
        ],
    )
