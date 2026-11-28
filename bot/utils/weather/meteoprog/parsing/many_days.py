"""Weather for a week or two weeks."""
from bs4 import BeautifulSoup, Tag

from ...emoji import get_weather_emoji_by_
from ...forecast import DaySummary, ManyDaysForecast
from ...request import get_soup_by_
from .common import (
    INFO,
    get_text_from_,
    get_day_buttons_from_,
    get_day_panels_from_,
    get_times_of_day_from_,
    get_weather_details_by_,
)


def get_many_days_forecast() -> ManyDaysForecast:
    """For getting the weather for a week or two weeks."""
    soup = get_soup_by_(INFO.generated_url, INFO.lang_code)
    forecast = ManyDaysForecast(title=get_many_days_title(soup))
    _fill_days_of_(forecast, soup)
    return forecast


def get_many_days_title(soup: BeautifulSoup) -> str:
    """For getting title from the given soup"""
    title = get_text_from_(soup.find("h1"))
    return f"{title} | {INFO.time_title.capitalize()}".strip()


def _fill_days_of_(forecast: ManyDaysForecast, soup: BeautifulSoup) -> None:
    """For filling the days (and temperatures for the graph)
    from the day buttons and panels.
    A day the site shows broken ends the list (the days before are kept)."""
    day_buttons = get_day_buttons_from_(soup)[: 7 if INFO.about_week else 14]
    panels = get_day_panels_from_(soup, list(range(len(day_buttons))))

    for index, day_button in enumerate(day_buttons):
        try:
            day = _get_day_summary_from_(day_button, forecast)
            day.details = (
                get_weather_details_by_(
                    get_times_of_day_from_(panels[index])[2]  # afternoon
                )
                if index in panels
                else None
            )
        except (AttributeError, IndexError):
            break
        forecast.days.append(day)


def _get_day_summary_from_(
    day_button: Tag, forecast: ManyDaysForecast
) -> DaySummary:
    """For getting the short weather of a day from its button
    (its temperatures go to the graph data of the forecast)."""
    spans = day_button.find_all("span", recursive=False)
    day_title, day_date = spans[0].text.strip(), spans[1].text.strip()
    temp_max, temp_min = spans[2].text.strip(), spans[3].text.strip()

    key = f"{day_title} ({day_date.split()[0]})"
    forecast.max_temps[key] = int(temp_max[:-2])  # [:-2] - remove "°C"
    forecast.min_temps[key] = int(temp_min[:-2])  # [:-2] - remove "°C"

    # e.g. "+14°C..+18°C, хмарно, невеликий дощ"
    description = day_button.get("title", "").split(", ", 1)[-1].capitalize()
    return DaySummary(
        day_title=day_title,
        day_date=day_date,
        temperature_max=temp_max,
        temperature_min=temp_min,
        emoji=get_weather_emoji_by_(description, INFO.lang_code),
        description=description,
    )
