from typing import Union

from aiogram import Dispatcher, F
from aiogram.types import ErrorEvent, Message, CallbackQuery

from utils.db.migrations import upgrade_db_to_head
from utils.admins import notify_admins_on_startup_of_
from utils.error import (
    send_message_about_error,
    send_weather_provider_server_error,
    get_error_name_of_,
)
from utils.weather.request import WeatherProviderServerError
from utils.bot_commands import set_default_commands_for_
from utils.scheduler import get_scheduler
from middlewares import (
    LanguageMiddleware,
    CallbackQueryTimeoutMiddleware,
)

from bot import bot, i18n
from handlers import handlers_router


dispatcher = Dispatcher()

# * One in-memory job sends the mailing every 15 minutes to those
# * whose local mailing time it is (no job per user in the database)
scheduler = get_scheduler()


@dispatcher.error(
    F.update.message.as_("event") | F.update.callback_query.as_("event")
)
async def handle_all_errors(
    error_event: ErrorEvent, event: Union[Message, CallbackQuery]
):
    """Handles all errors."""
    error = error_event.exception
    if isinstance(error, WeatherProviderServerError):
        message = event if isinstance(event, Message) else event.message
        await send_weather_provider_server_error(message, error)
        return
    await send_message_about_error(
        event, str(error), error_place=f" {get_error_name_of_(error)}"
    )


@dispatcher.startup()
async def on_startup() -> None:
    """Runs useful functions on bot startup."""
    upgrade_db_to_head()  # * Schema only via Alembic migrations

    scheduler.start()
    scheduler.print_jobs()

    _register_routers()
    _register_middlewares()
    await set_default_commands_for_(bot)
    await notify_admins_on_startup_of_(bot)


def _register_routers() -> None:
    dispatcher.include_router(handlers_router)


def _register_middlewares() -> None:
    LanguageMiddleware(i18n).setup(dispatcher)
    dispatcher.callback_query.middleware(CallbackQueryTimeoutMiddleware())


if __name__ == "__main__":
    dispatcher.run_polling(bot)
