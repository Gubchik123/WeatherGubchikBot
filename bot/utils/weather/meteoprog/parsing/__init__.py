"""Parsing of meteoprog.com: forecasts as data (get_forecast_by_)
and as message texts (get_information_*) — the provider interface."""
from typing import Dict, Union

from ... import render
from ...forecast import (
    NowForecast,
    HourlyForecast,
    DayForecast,
    ManyDaysForecast,
)
from .common import INFO
from .now import get_forecast_for_now
from .hourly import get_hourly_forecast
from .one_day import get_one_day_forecast
from .many_days import get_many_days_forecast


Forecast = Union[NowForecast, HourlyForecast, DayForecast, ManyDaysForecast]

# Temperatures of the last forecast for many days (for the graph)
MAX_TEMPS: Dict[str, int] = {}
MIN_TEMPS: Dict[str, int] = {}


def get_forecast_by_(data: dict) -> Forecast:
    """For getting the forecast data by the given search data"""
    INFO.set(**data)

    if (
        data.get("hourly", False)
        and (INFO.about_today or INFO.about_tomorrow)
        and not INFO.about_many_days
    ):
        return get_hourly_forecast()
    if INFO.about_now:
        return get_forecast_for_now()
    if INFO.about_one_day:
        return get_one_day_forecast()
    return _get_many_days_forecast()


def get_information_about_weather_by_(data: dict) -> str:
    """For getting result weather message about weather"""
    return get_text_by_(get_forecast_by_(data))


def get_text_by_(forecast: Forecast) -> str:
    """For getting the message text of the given forecast"""
    if isinstance(forecast, HourlyForecast):
        return render.get_hourly_text_by_(forecast)
    if isinstance(forecast, NowForecast):
        return render.get_now_text_by_(forecast)
    if isinstance(forecast, DayForecast):
        return render.get_one_day_text_by_(forecast)
    return render.get_many_days_text_by_(forecast)


def get_information_for_now() -> str:
    """For getting result weather message for now."""
    return render.get_now_text_by_(get_forecast_for_now())


def get_information_about_one_day() -> str:
    """For getting result weather message about one day"""
    return render.get_one_day_text_by_(get_one_day_forecast())


def get_information_about_many_days() -> str:
    """For getting result weather message about many days"""
    return render.get_many_days_text_by_(_get_many_days_forecast())


def _get_many_days_forecast() -> ManyDaysForecast:
    """For getting the forecast for many days
    (and keeping its temperatures for the graph)."""
    MAX_TEMPS.clear()
    MIN_TEMPS.clear()
    forecast = get_many_days_forecast()
    MAX_TEMPS.update(forecast.max_temps)
    MIN_TEMPS.update(forecast.min_temps)
    return forecast
