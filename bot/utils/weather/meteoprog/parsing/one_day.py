"""Weather of one day (today, tomorrow or a day by its number)."""
from typing import List, Optional

from bs4 import BeautifulSoup, Tag

from ...emoji import get_weather_emoji_by_, get_moon_emoji_by_
from ...forecast import AstroInfo, DayForecast, DayInHistory, TimeOfDayForecast
from ...request import get_soup_by_
from .common import (
    INFO,
    get_day_index,
    get_text_from_,
    get_day_buttons_from_,
    get_day_panels_from_,
    get_times_of_day_from_,
    get_weather_details_by_,
    get_fragment_soup_by_name_,
)


def get_one_day_forecast() -> DayForecast:
    """For getting the weather of the selected day."""
    soup = get_soup_by_(INFO.generated_url, INFO.lang_code)
    index = get_day_index()
    panel = get_day_panels_from_(soup, [index])[index]
    astro = _get_astro_from_(panel)
    return DayForecast(
        title=get_one_day_title(soup),
        astro=astro,
        moon_emoji=(
            get_moon_emoji_by_(astro[3].value) if len(astro) > 3 else ""
        ),
        times_of_day=[
            _get_time_of_day_from_(time_of_day)
            for time_of_day in get_times_of_day_from_(panel)
        ],
        day_in_history=get_day_in_history(soup) if index == 0 else None,
    )


def get_one_day_title(soup: BeautifulSoup) -> str:
    """For getting title from the given soup"""
    h1 = get_text_from_(soup.find("h1"))
    day_button = get_day_buttons_from_(soup)[get_day_index()]
    return f"{h1} | {get_subtitle_from(day_button).capitalize()}"


def get_subtitle_from(day_button: Tag) -> str:
    """For getting subtitle (day and date) from the given day button"""
    spans = day_button.find_all("span", recursive=False)
    return f"{spans[0].text.strip()} ({spans[1].text.strip()})"


def _get_astro_from_(panel: Tag) -> List[AstroInfo]:
    """For getting sunrise, sunset, day length and moon phase."""
    sunrise_icon = panel.find("i", class_="icon-sunrise")
    all_astro_li = (
        sunrise_icon.find_parent("ul").find_all("li") if sunrise_icon else []
    )
    return [
        AstroInfo(
            label=li.find("span").find(string=True).strip(),
            value=li.find("b").text.strip(),
        )
        for li in all_astro_li
    ]


def _get_time_of_day_from_(time_of_day: Tag) -> TimeOfDayForecast:
    """For getting the weather at night, in the morning, ..."""
    description = time_of_day.find("i", title=True)["title"].strip()
    return TimeOfDayForecast(
        title=time_of_day.find("p").text.strip(),
        temperature=time_of_day.find(
            "span", class_="font-numeric"
        ).text.strip(),
        feels_like=get_text_from_(time_of_day.find("b").find_parent("p")),
        emoji=get_weather_emoji_by_(description, INFO.lang_code),
        description=description,
        details=get_weather_details_by_(time_of_day),
    )


def get_day_in_history(soup: BeautifulSoup) -> Optional[DayInHistory]:
    """For getting weather info about the day in history from the given soup."""
    try:
        fragment = get_fragment_soup_by_name_(soup, "weatherarchivecity")
    except Exception:
        return None  # It's an additional info, so it's not critical
    section = fragment.find("section")
    if section is None:
        return None
    h2 = section.find("h2")
    date = h2.find_next_sibling("span")
    return DayInHistory(
        title=h2.text.strip(),
        date=date.text.strip() if date else None,
        paragraphs=[p.text.strip() for p in section.find_all("p")],
    )
