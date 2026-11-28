from typing import List

from aiogram.utils.i18n import gettext as _
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from utils.weather import get_weather_provider_module_by_

from .profile import get_back_to_profile_inline_button


def _get_cities_inline_keyboard_builder(
    cities: List[str],
) -> InlineKeyboardBuilder:
    """Returns an inline keyboard with the given cities."""
    inline_keyboard_builder = InlineKeyboardBuilder()

    for index, city in enumerate(cities):
        keyboard_add_method = (
            inline_keyboard_builder.add
            if index % 2
            else inline_keyboard_builder.row
        )
        keyboard_add_method(
            InlineKeyboardButton(
                text=city.title(),
                callback_data=f"btn_city_title:{city}",
            )
        )
    return inline_keyboard_builder


def get_cities_inline_keyboard(
    cities: List[str],
) -> InlineKeyboardMarkup:
    """Returns an inline keyboard with all the given cities."""
    inline_keyboard_builder = _get_cities_inline_keyboard_builder(cities)
    return inline_keyboard_builder.as_markup()


def get_cities_with_expand_inline_keyboard(
    cities: List[str],
) -> InlineKeyboardMarkup:
    """Returns an inline keyboard with the expand button."""
    inline_keyboard_builder = _get_cities_inline_keyboard_builder(cities)
    inline_keyboard_builder.row(
        InlineKeyboardButton(
            text="🔽", callback_data="btn_all_user_search_cities"
        )
    )
    return inline_keyboard_builder.as_markup()


def get_cities_with_retry_inline_keyboard(
    cities: List[str],
) -> InlineKeyboardMarkup:
    """Returns an inline keyboard with the retry button."""
    inline_keyboard_builder = _get_cities_inline_keyboard_builder(cities)
    inline_keyboard_builder.row(
        InlineKeyboardButton(
            text=_("Retry the input"),
            callback_data="btn_retry_weather_city",
        )
    )
    return inline_keyboard_builder.as_markup()


def get_cities_with_delete_inline_keyboard(
    cities: List[str],
) -> InlineKeyboardMarkup:
    """Returns an inline keyboard with the delete button."""
    inline_keyboard_builder = _get_cities_inline_keyboard_builder(cities)
    inline_keyboard_builder.row(
        InlineKeyboardButton(
            text="🗑️", callback_data="btn_delete_selected_search_cities"
        )
    )
    inline_keyboard_builder.row(get_back_to_profile_inline_button())
    return inline_keyboard_builder.as_markup()


def get_period_inline_keyboard(weather_provider: str) -> InlineKeyboardMarkup:
    """Returns an inline keyboard with the forecast periods."""
    info = get_weather_provider_module_by_(weather_provider).SelectedInfo
    rows = (
        ((_("Now"), info.now),),
        ((_("Today"), info.today), (_("Tomorrow"), info.tomorrow)),
        ((_("Week"), info.week), (_("Fortnight"), info.fortnight)),
    )
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=title,
                    callback_data=f"btn_period:{title.lower()}:{time}",
                )
                for title, time in row
            ]
            for row in rows
        ]
    )
