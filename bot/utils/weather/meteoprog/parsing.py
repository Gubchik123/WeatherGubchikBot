import re
from typing import Dict, List, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag
from aiogram.utils.i18n import gettext as _

from .selected_info import SelectedInfo

from ..request import get_soup_by_, get_fragment_soup_by_
from ..emoji import get_weather_emoji_by_, get_moon_emoji_by_


INFO = SelectedInfo()

MAX_TEMPS: Dict[str, int] = {}
MIN_TEMPS: Dict[str, int] = {}

BASE_URL = "https://www.meteoprog.com"


def get_information_about_weather_by_(data: dict) -> str:
    """For getting result weather message about weather"""
    INFO.set(**data)

    if (
        data.get("hourly", False)
        and (INFO.about_today or INFO.about_tomorrow)
        and not INFO.about_many_days
    ):
        return get_information_for_hourly()
    if INFO.about_now:
        return get_information_for_now()
    if INFO.about_one_day:
        return get_information_about_one_day()
    return get_information_about_many_days()


def _get_day_index() -> int:
    """For getting index of the selected day (0 - today, 1 - tomorrow, ...)"""
    if INFO.day_index is not None:
        return INFO.day_index
    return 0 if INFO.about_today else 1


def _get_text_from_(tag: Tag) -> str:
    """For getting text from the given tag without extra whitespaces"""
    return " ".join(" ".join(tag.stripped_strings).split()).replace(" %", "%")


def _get_fragment_soup_by_(soup: BeautifulSoup, name: str) -> BeautifulSoup:
    """For getting soup of the lazy loaded page fragment by the given name"""
    element = soup.find(
        attrs={"data-rest-url": lambda url: url and f"/{name}/" in url}
    )
    if element is None:
        return BeautifulSoup("", "lxml")
    return get_fragment_soup_by_(
        urljoin(BASE_URL, element["data-rest-url"]), INFO.lang_code
    )


def get_information_for_hourly() -> str:
    """For getting hourly weather forecast for today or tomorrow."""
    soup = get_soup_by_(INFO.generated_url, INFO.lang_code)
    day_title, table = _get_hourly_day_title_and_table_from_(soup)
    return (
        f"<b>{get_hourly_title(soup)} | {day_title}</b>\n\n"
        f"{_get_hourly_weather_info_from_(table)}"
    )


def get_hourly_title(soup: BeautifulSoup) -> str:
    """For getting title for hourly forecast."""
    hourly = soup.find("article", id="hourly")
    title_tag = hourly.find("h2") if hourly else soup.find("h1")
    return (
        _get_text_from_(title_tag)
        .replace(", meteograms", "")
        .replace(" та метеограми", "")
        .replace(" и метеограммы", "")
    )


def _get_hourly_day_title_and_table_from_(
    soup: BeautifulSoup,
) -> tuple[str, Tag]:
    """For getting day title and hourly table of the selected day.
    Only today is on the page, next days are loaded from the fragment."""
    index = _get_day_index()
    panel = soup.find(attrs={"data-tab-panel": "hourly"})
    day_titles: List[Tag] = panel.find_all("h3") if panel else []

    if index >= len(day_titles):
        fragment = _get_fragment_soup_by_(soup, "meteogramshourlydetails")
        days = fragment.find(attrs={"data-rest-part": "days"}) or fragment
        day_titles += days.find_all("h3")

    h3 = day_titles[index]
    day = h3.find_next_sibling("span")
    day_title = _get_text_from_(h3)
    if day:
        day_title += f" ({_get_text_from_(day)})"
    return day_title, h3.find_next("table")


def _get_hourly_weather_info_from_(table: Tag) -> str:
    """Parse hourly weather data from the hourly table."""
    header_texts = [th.text.strip() for th in table.find_all("th")]
    text = ""

    for row in table.find_all("tr"):
        cols = row.find_all("td")
        if len(cols) < 7:
            continue
        # Get temperature emoji from icon
        temp_icon = cols[1].find("i", title=True)
        temp_emoji = ""
        description = ""
        if temp_icon:
            description = temp_icon["title"].strip()
            temp_emoji = get_weather_emoji_by_(description, INFO.lang_code)
            description = f"{description.capitalize()}\n"
        # Get wind direction from title and arrow rotation
        wind_direction = cols[6].find("span", title=True)
        wind_description = ""
        wind_icon = "🌬️"
        if wind_direction:
            wind_description = f", {wind_direction['title'].strip()}"
            wind_icon = _get_wind_icon_by_(wind_direction)

        text += (
            f"<b>{_get_text_from_(cols[0])}</b> {temp_emoji} {_get_text_from_(cols[1])}\n"
            f"{description}"
            f"<blockquote expandable>"
            f"<i>{header_texts[2]}:</i> {_get_text_from_(cols[2])} ({_get_text_from_(cols[3])}) 💧 "
            f"<i>{header_texts[4]}:</i> {_get_text_from_(cols[4])} 🌡️ "
            f"<i>{header_texts[5]}:</i> {_get_text_from_(cols[5])} 💦 "
            f"<i>{header_texts[6]}{wind_description}:</i> {_get_text_from_(cols[6])} {wind_icon} "
            f"</blockquote>\n\n"
        )
    return text


def get_information_for_now() -> str:
    """For getting result weather message for now."""
    soup = get_soup_by_(INFO.generated_url, INFO.lang_code)
    return _get_weather_info_for_now_from_(soup)


def _get_weather_info_for_now_from_(soup: BeautifulSoup) -> str:
    """For getting weather message for now."""
    block = soup.find("h1").find_parent("section")
    # Temperature (skip numbers without "°", e.g. weather alerts count)
    temp = block.find("span", string=lambda s: s and "°" in s).text.strip()
    # Feels like (e.g. "Відчувається як <b>+11°</b> <span>Прохолодно</span>")
    feels_like_b = block.find("b", string=lambda s: s and "°" in s)
    feels_like_p = feels_like_b.find_parent("p")
    feels_like_label = feels_like_p.find(string=True).strip()
    feels_like = f"{feels_like_label} {feels_like_b.text.strip()}C"
    feeling = feels_like_p.find("span")
    if feeling:
        feels_like += f" ({_get_text_from_(feeling)})"
    # Description
    desc = feels_like_p.find_next_sibling("p").text.strip()
    # Details
    details = block.find("div", class_="today-card__atmosphere").find_all(
        "div", recursive=False
    )

    text = (
        f"<b>{_get_text_from_(block.find('h2'))}</b>\n\n"
        f"{temp}C {get_weather_emoji_by_(desc, INFO.lang_code)}\n"
        f"{feels_like}\n\n"
        f"{desc}\n<blockquote expandable>"
    )
    for detail in details:
        title, value = detail.find_all("p")[:2]
        label, hint = title.text.strip(), detail.get("title", "")
        if hint.startswith(label):  # e.g. "Вітер, північно-західний"
            label = hint
        elif hint:  # e.g. "AQI (Хороше повітря)"
            label += f" ({hint})"
        text += (
            f"<i>{label}:</i> "
            f"{_get_text_from_(value)} {_get_weather_detail_icon_by_(detail)}\n"
        )
    return f"{text}</blockquote>"


def _get_weather_detail_icon_by_(element: Tag) -> str:
    """For getting emoji by the svg icon (<use href="#mp-icon-...">)"""
    use = element.find("use")
    icon_name = use.get("href", "").split("-")[-1] if use else ""
    if icon_name == "wind":
        return _get_wind_icon_by_(element)
    return {
        "pop": "💧",
        "rainfall": "🌂",
        "pressure": "🌡️",
        "humidity": "💦",
        "uv": "📉",
        "geomagnetic": "🧲",
    }.get(icon_name, "")


def _get_wind_icon_by_(element: Tag) -> str:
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
    return {
        0: "⬆️🌬️",
        45: "↗️🌬️",
        90: "➡️🌬️",
        135: "↘️🌬️",
        180: "⬇️🌬️",
        225: "↙️🌬️",
        270: "⬅️🌬️",
        315: "↖️🌬️",
    }.get(int(degrees[0]) % 360, "🌬️")


def _get_day_buttons_from_(soup: BeautifulSoup) -> List[Tag]:
    """For getting buttons of the days (title, date, icon, max and min temp)"""
    return soup.find_all(
        "button",
        attrs={"data-tab-target": lambda t: t and t.startswith("day-")},
    )


def _get_day_panels_from_(
    soup: BeautifulSoup, indexes: List[int]
) -> Dict[int, Tag]:
    """For getting panels of the days by the given indexes.
    Only today and tomorrow are on the page, others are loaded from the fragment."""
    panels: Dict[int, Tag] = {}
    fragment: Optional[BeautifulSoup] = None

    for index in indexes:
        panel = soup.find(attrs={"data-tab-panel": f"day-{index}"})
        if panel is None:
            continue
        slot = panel.find(attrs={"data-rest-slot": True})
        if slot is not None:
            if fragment is None:
                fragment = _get_fragment_soup_by_(
                    soup, "weatherdaybydayslider"
                )
            panel = fragment.find(attrs={"data-rest-part": slot["data-rest-slot"]})
        if panel is not None:
            panels[index] = panel
    return panels


def get_information_about_one_day() -> str:
    """For getting result weather message about one day"""
    soup = get_soup_by_(INFO.generated_url, INFO.lang_code)
    index = _get_day_index()
    panel = _get_day_panels_from_(soup, [index])[index]
    return (
        f"<b>{get_one_day_title(soup)}</b>\n\n"
        f"{get_weather_info_about_day_from_(panel)}"
        f"{get_info_about_day_in_history(soup) if index == 0 else ''}"
    )


def get_information_about_many_days() -> str:
    MAX_TEMPS.clear()
    MIN_TEMPS.clear()

    soup = get_soup_by_(INFO.generated_url, INFO.lang_code)
    return (
        f"<b>{get_many_days_title(soup)}</b>\n\n"
        f"{get_weather_info_about_many_days_from_(soup)}"
    )


def get_one_day_title(soup: BeautifulSoup) -> str:
    """For getting title from the given soup"""
    h1 = _get_text_from_(soup.find("h1"))
    day_button = _get_day_buttons_from_(soup)[_get_day_index()]
    return f"{h1} | {get_subtitle_from(day_button).capitalize()}"


def get_subtitle_from(
    day_button: Tag, with_temp: Optional[bool] = False
) -> str:
    """For getting subtitle from the given day button"""
    spans = day_button.find_all("span", recursive=False)
    day_title, day_date = spans[0].text.strip(), spans[1].text.strip()
    temp = ""
    if with_temp:
        temp_max, temp_min = spans[2].text.strip(), spans[3].text.strip()
        key = f"{day_title} ({day_date.split()[0]})"
        MAX_TEMPS[key] = int(temp_max[:-2])  # [:-2] - remove "°C"
        MIN_TEMPS[key] = int(temp_min[:-2])  # [:-2] - remove "°C"
        temp = (
            f": {temp_max}"
            if MAX_TEMPS[key] == MIN_TEMPS[key]
            else f": {temp_min} ... {temp_max}"
        )
    return f"{day_title} ({day_date}){temp}"


def _get_times_of_day_from_(panel: Tag) -> List[Tag]:
    """For getting blocks of night, morning, day and evening"""
    return panel.find("div", class_="grid").find_all("div", recursive=False)


def get_weather_info_about_day_from_(panel: Tag) -> str:
    text = ""

    sunrise_icon = panel.find("i", class_="icon-sunrise")
    all_astro_li = (
        sunrise_icon.find_parent("ul").find_all("li") if sunrise_icon else []
    )
    for index, astro_li in enumerate(all_astro_li):
        astro_li_text = f"{astro_li.find('span').find(string=True).strip()} — {astro_li.find('b').text.strip()}"
        text += f"{'🌅🌆🕐🌚'[index]} {astro_li_text} "
        text += (
            "\n"
            if index != 3
            else get_moon_emoji_by_(astro_li_text.split(" — ")[-1]) + "\n"
        )
    text += "\n"

    day_emojis = ("🌃", "🌇", "🏙️", "🌆")

    for index, time_of_day in enumerate(_get_times_of_day_from_(panel)):
        title = time_of_day.find("p").text.strip()
        description = time_of_day.find("i", title=True)["title"].strip()
        temperature = time_of_day.find("span", class_="font-numeric").text.strip()
        feels_like = _get_text_from_(time_of_day.find("b").find_parent("p"))
        text += (
            f"{day_emojis[index]} <b>{title}: {temperature} ({feels_like})</b> "
            f"{get_weather_emoji_by_(description, INFO.lang_code)}\n"
            f"{description.capitalize()}\n"
            f"{get_weather_details_by_(time_of_day)}\n"
        )
    return text


def get_weather_details_by_(time_of_day: Tag) -> str:
    """For getting weather details on the given time of day"""
    weather_details = ""
    for info in time_of_day.find("ul").find_all("li"):
        weather_details += (
            f"<i>{info.get('title')}:</i> "
            f"{_get_text_from_(info)} {_get_weather_detail_icon_by_(info)}\n"
        )
    return f"<blockquote expandable>{weather_details}</blockquote>"


def get_info_about_day_in_history(soup: BeautifulSoup) -> str:
    """For getting weather info about the day in history from the given soup."""
    try:
        fragment = _get_fragment_soup_by_(soup, "weatherarchivecity")
    except Exception:
        return ""  # It's an additional info, so it's not critical
    day_in_history_section = fragment.find("section")
    if day_in_history_section is None:
        return ""
    h2 = day_in_history_section.find("h2")
    date = h2.find_next_sibling("span")
    text = "<blockquote expandable>"
    text += h2.text.strip()
    text += f" ({date.text.strip()})" if date else ""
    for p in day_in_history_section.find_all("p"):
        text += f"\n\n{p.text.strip()}"
    text += "</blockquote>"
    return text


def get_many_days_title(soup: BeautifulSoup) -> str:
    """For getting title from the given soup"""
    title = _get_text_from_(soup.find("h1"))
    return f"{title} | {INFO.time_title.capitalize()}".strip()


def get_weather_info_about_many_days_from_(
    soup: BeautifulSoup,
) -> str:
    """For getting weather info about many days from the day buttons and panels"""
    day_buttons = _get_day_buttons_from_(soup)[: 7 if INFO.about_week else 14]
    panels = _get_day_panels_from_(soup, list(range(len(day_buttons))))
    text = ""

    for day, day_button in enumerate(day_buttons):
        try:
            title = get_subtitle_from(day_button, with_temp=True)
            # e.g. "+14°C..+18°C, хмарно, невеликий дощ"
            description = (
                day_button.get("title", "").split(", ", 1)[-1].capitalize()
            )
            weather_details = (
                get_weather_details_by_(_get_times_of_day_from_(panels[day])[2])
                if day in panels
                else ""
            )
            text += (
                f"<b>{title}</b> {get_weather_emoji_by_(description, INFO.lang_code)}\n"
                f"{description}\n"
                f"{weather_details}\n"
            )
        except (AttributeError, IndexError):
            break
    return text
