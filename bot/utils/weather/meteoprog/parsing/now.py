"""Weather right now."""
from bs4 import BeautifulSoup

from ...emoji import get_weather_emoji_by_
from ...forecast import Detail, NowForecast
from ...request import get_soup_by_
from .common import INFO, get_text_from_, get_weather_detail_icon_by_


def get_forecast_for_now() -> NowForecast:
    """For getting the weather for now."""
    soup = get_soup_by_(INFO.generated_url, INFO.lang_code)
    return get_now_forecast_from_(soup)


def get_now_forecast_from_(soup: BeautifulSoup) -> NowForecast:
    """For getting the weather for now from the page."""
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
        feels_like += f" ({get_text_from_(feeling)})"
    description = feels_like_p.find_next_sibling("p").text.strip()
    details = block.find("div", class_="today-card__atmosphere").find_all(
        "div", recursive=False
    )
    return NowForecast(
        title=get_text_from_(block.find("h2")),
        temperature=temp,
        emoji=get_weather_emoji_by_(description, INFO.lang_code),
        feels_like=feels_like,
        description=description,
        details=[_get_detail_from_(detail) for detail in details],
    )


def _get_detail_from_(detail) -> Detail:
    """For getting a weather detail of the "now" card."""
    title, value = detail.find_all("p")[:2]
    label, hint = title.text.strip(), detail.get("title", "")
    if hint.startswith(label):  # e.g. "Вітер, північно-західний"
        label = hint
    elif hint:  # e.g. "AQI (Хороше повітря)"
        label += f" ({hint})"
    return Detail(
        label=label,
        value=get_text_from_(value),
        icon=get_weather_detail_icon_by_(detail),
    )
