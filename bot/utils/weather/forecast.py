"""Parsed weather forecast data (what a provider found on its site).

Texts of the messages are made from it by utils/weather/render.py,
so the same data can be shown in another way (e.g. a widget).
Values are already formatted strings as on the site ("+12°C", "5 м/с").
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Detail:
    """One weather detail, e.g. humidity: label, value and emoji icon."""

    label: str
    value: str
    icon: str = ""


@dataclass
class NowForecast:
    """Weather right now."""

    title: str
    temperature: str  # e.g. "+12°" (without "C")
    emoji: str
    feels_like: str  # e.g. "Відчувається як +11°C (Прохолодно)"
    description: str
    details: List[Detail] = field(default_factory=list)


@dataclass
class HourForecast:
    """Weather at one hour of the hourly forecast."""

    time: str
    temperature: str
    emoji: str
    description: str  # Empty if the site has no description
    details: List[Detail] = field(default_factory=list)


@dataclass
class HourlyForecast:
    """Hourly weather of one day."""

    title: str
    day_title: str
    hours: List[HourForecast] = field(default_factory=list)


@dataclass
class AstroInfo:
    """Sunrise, sunset, day length or moon phase of a day."""

    label: str
    value: str


@dataclass
class TimeOfDayForecast:
    """Weather at night, in the morning, afternoon or evening."""

    title: str
    temperature: str
    feels_like: str
    emoji: str
    description: str
    details: List[Detail] = field(default_factory=list)


@dataclass
class DayInHistory:
    """What the weather was on this day in the past."""

    title: str
    date: Optional[str]
    paragraphs: List[str] = field(default_factory=list)


@dataclass
class DayForecast:
    """Weather of one day by the time of day."""

    title: str
    astro: List[AstroInfo] = field(default_factory=list)
    moon_emoji: str = ""
    times_of_day: List[TimeOfDayForecast] = field(default_factory=list)
    day_in_history: Optional[DayInHistory] = None


@dataclass
class DaySummary:
    """Short weather of a day in a forecast for many days."""

    day_title: str  # e.g. "Пн"
    day_date: str  # e.g. "1 грудня"
    temperature_max: str  # e.g. "+5°C"
    temperature_min: str
    emoji: str
    description: str
    details: Optional[List[Detail]] = None  # Afternoon details if known


@dataclass
class ManyDaysForecast:
    """Weather for a week or two."""

    title: str
    days: List[DaySummary] = field(default_factory=list)
    # For the graph: "day title (date number)" -> temperature
    max_temps: Dict[str, int] = field(default_factory=dict)
    min_temps: Dict[str, int] = field(default_factory=dict)
