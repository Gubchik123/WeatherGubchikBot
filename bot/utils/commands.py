"""Arguments of the /weather and /mailing commands (and the inline query):
validation into the search data or an error message key."""
from typing import Dict, List, Union

from aiogram.utils.i18n import gettext as _

from data.config import LANGUAGES, MAILING_TIMES, WEATHER_PROVIDERS

from .weather import get_weather_provider_module_by_


WEATHER_ARGUMENTS_COUNT = 4  # language, provider, city, period
MAILING_ARGUMENTS_COUNT = 6  # + time, mute
MUTE_VALUES = {"True": True, "t": True, "1": True}
NOT_MUTE_VALUES = {"False": False, "f": False, "0": False}


def get_arguments_from_(text: str) -> List[str]:
    """Returns the arguments of the command text (without the command)."""
    return text.strip().split(" ")[1:]


async def get_weather_data_by_(args: List[str]) -> Union[dict, str]:
    """Returns the search data by the /weather arguments
    or the error message key (see get_weather_error_message_by_)."""
    if len(args) != WEATHER_ARGUMENTS_COUNT:
        return "length"
    return await _get_search_data_by_(*args)


async def get_mailing_data_by_(args: List[str]) -> Union[dict, str]:
    """Returns the mailing data by the /mailing arguments
    or the error message key (see get_mailing_error_message_by_)."""
    if len(args) != MAILING_ARGUMENTS_COUNT:
        return "length"
    language, provider, city, period, time_int, mute = args
    data = await _get_search_data_by_(language, provider, city, period)
    if isinstance(data, str):
        return data
    if not time_int.isdecimal() or int(time_int) not in MAILING_TIMES:
        return "time"
    if mute not in MUTE_VALUES and mute not in NOT_MUTE_VALUES:
        return "mute"
    data.update(
        time_title=period.capitalize(),
        mute=mute in MUTE_VALUES,
        time_int=int(time_int),
    )
    return data


async def _get_search_data_by_(
    language: str, provider: str, city: str, period: str
) -> Union[dict, str]:
    """Returns the search data or the error message key."""
    if language not in LANGUAGES:
        return "language"
    if provider not in WEATHER_PROVIDERS:
        return "weather_provider"

    module = get_weather_provider_module_by_(provider)
    result_city, is_city_match_100 = await module.get_searched_data_with_(
        city.lower(), language
    )
    if not is_city_match_100:
        return "city"
    time = module.INFO.get_time_by_(period)
    if time is None:
        return "period"
    return {
        "city": result_city,
        "city_title": city.capitalize(),
        "time": time,
        "time_title": period,
        "lang_code": language,
        "type": "weather" if time != "review" else time,
        "weather_provider": provider,
    }


def get_weather_error_message_by_(error: str) -> str:
    """Returns the error message of the /weather arguments by its key."""
    return _get_weather_error_messages().get(error)


def get_mailing_error_message_by_(error: str) -> str:
    """Returns the error message of the /mailing arguments by its key."""
    times = ", ".join(map(str, MAILING_TIMES))
    return {
        **_get_weather_error_messages(),
        "length": _(
            "❌ Invalid number of arguments. Expected 6 arguments: "
            "[language code: {languages}] [weather provider: {providers}] "
            "[city] [period] [time: {times}] [mute: True (t,1) / False (f,0)]) "
        ).format(
            languages=", ".join(LANGUAGES),
            providers=", ".join(WEATHER_PROVIDERS),
            times=times,
        ),
        "time": _("❌ Unknown time. Expected one of: {times}").format(
            times=times
        ),
        "mute": _("❌ Invalid mute mode. Expected: True (t,1) or False (f,0)"),
    }.get(error)


def _get_weather_error_messages() -> Dict[str, str]:
    """Returns all error messages for the /weather command arguments."""
    languages = ", ".join(LANGUAGES)
    providers = ", ".join(WEATHER_PROVIDERS)
    return {
        "length": _(
            "❌ Invalid number of arguments. Expected 4 arguments: "
            "[language code: {languages}] [weather provider: {providers}] "
            "[city] [period]"
        ).format(languages=languages, providers=providers),
        "language": _(
            "❌ Unknown language code. Expected one of: {languages}"
        ).format(languages=languages),
        "weather_provider": _(
            "❌ Unknown weather provider. Expected one of: {providers}"
        ).format(providers=providers),
        "city": _("❌ Exact city not found. Fuzzy search is not allowed."),
        "period": _("❌ Invalid period."),
    }
