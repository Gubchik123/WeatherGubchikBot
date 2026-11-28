from typing import Union

from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.utils.i18n import I18n, gettext as _, lazy_gettext as __

from states.weather_search import WeatherSearch
from states.mailing_subscription import MailingSubscription
from states.utils import get_state_class_by_
from utils.decorators import before_handler_clear_state
from utils.weather import get_weather_provider_module_by_
from utils.db.crud.user import get_user_by_
from utils.db.crud.search_log import get_last_search_cities_by_
from keyboards.inline.weather import (
    get_cities_inline_keyboard,
    get_cities_with_expand_inline_keyboard,
)
from filters.is_private_chat_type import IsPrivateChatType

from .city_title import ask_about_city_title
from .period import ask_about_period
from ..other import handle_all_other_messages

router = Router()


@router.message(IsPrivateChatType(), F.text.lower() == __("weather forecast"))
@before_handler_clear_state
async def handle_weather(
    event: Union[Message, CallbackQuery],
    state: FSMContext,
    i18n: I18n,
    **kwargs
):
    """Starts the weather forecast search state."""
    await ask_about_city(event, i18n)
    await state.set_state(WeatherSearch.city)


@router.callback_query(F.data == "btn_retry_weather_city")
async def handle_retry_city(
    callback_query: CallbackQuery, state: FSMContext, i18n: I18n
):
    """Asks for the city again (back from the list of found cities)."""
    await ask_about_city(callback_query, i18n)
    state_class = await get_state_class_by_(state)
    await state.set_state(state_class.city)


async def ask_about_city(event: Union[Message, CallbackQuery], i18n: I18n):
    """Asks user to enter the city name."""
    if isinstance(event, Message):
        message = event
        answer_method = message.answer
    else:
        message = event.message
        answer_method = message.edit_text
    all_user_search_logs = await get_last_search_cities_by_(
        message.chat.id, i18n.current_locale
    )
    keyboard_method = (
        get_cities_inline_keyboard
        if len(all_user_search_logs) < 5
        else get_cities_with_expand_inline_keyboard
    )
    await answer_method(
        (
            _("Select or enter the name of the city / locality")
            if all_user_search_logs
            else _("Enter the name of the city / locality")
        ),
        reply_markup=keyboard_method(  # TODO: Add mailing city
            all_user_search_logs[:4]
        ),
    )


@router.callback_query(F.data == "btn_all_user_search_cities")
async def update_keyboard_with_all_user_search_cities(
    event: CallbackQuery, i18n: I18n
):
    """Updates the keyboard with all user search cities."""
    all_user_search_logs = await get_last_search_cities_by_(
        event.from_user.id, i18n.current_locale
    )
    await event.message.edit_reply_markup(
        reply_markup=get_cities_inline_keyboard(all_user_search_logs)
    )


# ! Only while a city is expected: in the period step a typed day number
# ! must reach check_period_message
@router.message(
    IsPrivateChatType(),
    StateFilter(WeatherSearch.city, MailingSubscription.city),
    F.text,
)
async def check_city_message(message: Message, i18n: I18n, state: FSMContext):
    """Requests search city and checks it."""
    current_state = await state.get_state()
    if not current_state:
        return await handle_all_other_messages(message)

    city = message.text.lower()
    searching_message = await message.answer(_("Searching..."))

    user = await get_user_by_(message.from_user.id)
    weather_provider_module = get_weather_provider_module_by_(
        user.weather_provider
    )
    result, is_match_100 = (
        await weather_provider_module.get_searched_data_with_(
            city, i18n.current_locale
        )
    )
    if is_match_100:
        await state.update_data(
            {
                "city": result,
                "city_title": city.capitalize(),
                "hourly": user.hourly,
            }
        )
        await ask_about_period(message, state)
    elif not result:
        await message.answer(_("No matching cities found. Please try again."))
        await ask_about_city(message, i18n)
    else:
        await state.set_data({"search_cities": result})
        await ask_about_city_title(message, state)

    await searching_message.delete()
