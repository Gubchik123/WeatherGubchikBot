"""HTML widgets of the bot (Bot API 10.4)."""
from utils.weather.forecast import (
    NowForecast,
    DayForecast,
    HourlyForecast,
    ManyDaysForecast,
)

from .weather import (
    get_widget_size,
    is_widget_size_ok,
    get_now_widget_html,
    get_day_widget_html,
    get_hourly_widget_html,
    get_many_days_widget_html,
)


def get_weather_widget_html_by_(forecast) -> str:
    """Returns the widget HTML of the forecast (meteoprog data)."""
    if isinstance(forecast, NowForecast):
        return get_now_widget_html(forecast)
    if isinstance(forecast, DayForecast):
        return get_day_widget_html(forecast)
    if isinstance(forecast, HourlyForecast):
        return get_hourly_widget_html(forecast)
    if isinstance(forecast, ManyDaysForecast):
        return get_many_days_widget_html(forecast)
    raise TypeError(f"Unknown forecast: {type(forecast).__name__}")
