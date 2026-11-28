from typing import Optional, Union

from aiogram.fsm.context import FSMContext

from .mailing_setup import MailingSetup
from .weather_search import WeatherSearch
from .mailing_subscription import MailingSubscription


STATE_CLASSES = {
    "WeatherSearch": WeatherSearch,
    "MailingSetup": MailingSetup,
    "MailingSubscription": MailingSubscription,
}
StateClass = Union[MailingSetup, WeatherSearch, MailingSubscription]


async def get_state_class_by_(
    fsm_context: FSMContext, default: StateClass = MailingSetup
) -> Optional[StateClass]:
    """Returns the state class of the current FSM state.
    Without a state — the default one: MailingSetup, as the steps shared
    with the search (city, period, mute, time) are opened without a state
    only from the mailing menu (changing one setting)."""
    current_state = await fsm_context.get_state()
    if current_state:
        return STATE_CLASSES.get(current_state.split(":")[0])
    return default
