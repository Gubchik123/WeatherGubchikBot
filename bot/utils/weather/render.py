"""Text (HTML) of the weather messages made from the parsed forecasts."""
from typing import List

from .forecast import (
    Detail,
    NowForecast,
    HourlyForecast,
    HourForecast,
    DayForecast,
    DayInHistory,
    TimeOfDayForecast,
    DaySummary,
    ManyDaysForecast,
)


ASTRO_EMOJIS = "🌅🌆🕐🌚"  # sunrise, sunset, day length, moon
TIME_OF_DAY_EMOJIS = ("🌃", "🌇", "🏙️", "🌆")  # night, morning, day, evening


def get_now_text_by_(forecast: NowForecast) -> str:
    """Returns the message about the weather right now."""
    details = "".join(
        f"<i>{detail.label}:</i> {detail.value} {detail.icon}\n"
        for detail in forecast.details
    )
    return (
        f"<b>{forecast.title}</b>\n\n"
        f"{forecast.temperature}C {forecast.emoji}\n"
        f"{forecast.feels_like}\n\n"
        f"{forecast.description}\n<blockquote expandable>"
        f"{details}</blockquote>"
    )


def get_hourly_text_by_(forecast: HourlyForecast) -> str:
    """Returns the message about the hourly weather of a day."""
    return f"<b>{forecast.title} | {forecast.day_title}</b>\n\n" + "".join(
        _get_hour_text_by_(hour) for hour in forecast.hours
    )


def _get_hour_text_by_(hour: HourForecast) -> str:
    """Returns the text about the weather at one hour."""
    description = (
        f"{hour.description.capitalize()}\n" if hour.description else ""
    )
    details = "".join(
        f"<i>{detail.label}:</i> {detail.value} {detail.icon} "
        for detail in hour.details
    )
    return (
        f"<b>{hour.time}</b> {hour.emoji} {hour.temperature}\n"
        f"{description}"
        f"<blockquote expandable>{details}</blockquote>\n\n"
    )


def get_one_day_text_by_(forecast: DayForecast) -> str:
    """Returns the message about the weather of one day."""
    return (
        f"<b>{forecast.title}</b>\n\n"
        f"{_get_astro_text_by_(forecast)}\n"
        + "".join(
            _get_time_of_day_text_by_(index, time_of_day)
            for index, time_of_day in enumerate(forecast.times_of_day)
        )
        + _get_day_in_history_text_by_(forecast.day_in_history)
    )


def _get_astro_text_by_(forecast: DayForecast) -> str:
    """Returns the lines about sunrise, sunset, day length and moon."""
    text = ""
    for index, astro in enumerate(forecast.astro):
        text += f"{ASTRO_EMOJIS[index]} {astro.label} — {astro.value} "
        text += forecast.moon_emoji + "\n" if index == 3 else "\n"
    return text


def _get_time_of_day_text_by_(
    index: int, time_of_day: TimeOfDayForecast
) -> str:
    """Returns the text about the weather at a time of day."""
    return (
        f"{TIME_OF_DAY_EMOJIS[index]} <b>{time_of_day.title}: "
        f"{time_of_day.temperature} ({time_of_day.feels_like})</b> "
        f"{time_of_day.emoji}\n"
        f"{time_of_day.description.capitalize()}\n"
        f"{get_details_block_by_(time_of_day.details)}\n"
    )


def get_details_block_by_(details: List[Detail]) -> str:
    """Returns the expandable block with the weather details."""
    lines = "".join(
        f"<i>{detail.label}:</i> {detail.value} {detail.icon}\n"
        for detail in details
    )
    return f"<blockquote expandable>{lines}</blockquote>"


def _get_day_in_history_text_by_(day: DayInHistory) -> str:
    """Returns the expandable block about the day in history (if any)."""
    if day is None:
        return ""
    date = f" ({day.date})" if day.date is not None else ""
    paragraphs = "".join(f"\n\n{paragraph}" for paragraph in day.paragraphs)
    return f"<blockquote expandable>{day.title}{date}{paragraphs}</blockquote>"


def get_many_days_text_by_(forecast: ManyDaysForecast) -> str:
    """Returns the message about the weather for many days."""
    return f"<b>{forecast.title}</b>\n\n" + "".join(
        _get_day_summary_text_by_(day) for day in forecast.days
    )


def _get_day_summary_text_by_(day: DaySummary) -> str:
    """Returns the short text about the weather of a day."""
    temperature = (
        f": {day.temperature_max}"
        if _get_degrees_from_(day.temperature_max)
        == _get_degrees_from_(day.temperature_min)
        else f": {day.temperature_min} ... {day.temperature_max}"
    )
    details = (
        get_details_block_by_(day.details) if day.details is not None else ""
    )
    return (
        f"<b>{day.day_title} ({day.day_date}){temperature}</b> {day.emoji}\n"
        f"{day.description}\n"
        f"{details}\n"
    )


def _get_degrees_from_(temperature: str) -> int:
    """Returns the number of degrees from e.g. "+5°C"."""
    return int(temperature[:-2])  # [:-2] - remove "°C"
