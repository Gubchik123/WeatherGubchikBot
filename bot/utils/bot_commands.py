from typing import Dict, List

from aiogram import Bot
from aiogram.types import (
    BotCommand,
    BotCommandScope,
    BotCommandScopeAllPrivateChats,
    BotCommandScopeAllGroupChats,
)


# * Telegram language codes (uk, not the bot's ua locale)
LANGUAGE_CODES = ("uk", "en", "ru")

# Command -> description by the language code
COMMANDS: Dict[str, Dict[str, str]] = {
    "start": {
        "uk": "Початок роботи з ботом",
        "en": "Start working with the bot",
        "ru": "Начало работы с ботом",
    },
    "help": {
        "uk": "Отримати основні правила використання",
        "en": "Get basic usage rules",
        "ru": "Получить основные правила использования",
    },
    "menu": {
        "uk": "Отримати головне меню",
        "en": "Get main menu",
        "ru": "Получить главное меню",
    },
    "moon": {
        "uk": "Отримати фазу місяця",
        "en": "Get moon phase",
        "ru": "Получить фазу луны",
    },
    "weather": {
        "uk": "Отримати прогноз погоди",
        "en": "Get weather forecast",
        "ru": "Получить прогноз погоды",
    },
    "profile": {
        "uk": "Отримати профіль користувача",
        "en": "Get user profile",
        "ru": "Получить профиль пользователя",
    },
    "mailing": {
        "uk": "Отримати меню розсилки / Підписатися або оновити розсилку",
        "en": "Get mailing menu / Sign up for or update the newsletter",
        "ru": "Получить меню рассылки / Подписаться на рассылку или обновить ее",
    },
    "goodbye": {
        "uk": "Призупинити роботу з ботом",
        "en": "Pause working with the bot",
        "ru": "Приостановить работу с ботом",
    },
    # Group chats only
    "group_mailing": {
        "uk": "Підписатися або оновити розсилку",
        "en": "Sign up for or update the newsletter",
        "ru": "Подписаться на рассылку или обновить ее",
    },
    "unsubscribe_mailing": {
        "uk": "Відписатися від розсилки",
        "en": "Unsubscribe from the newsletter",
        "ru": "Отписаться от рассылки",
    },
}

PRIVATE_CHAT_COMMANDS = (
    "start",
    "help",
    "menu",
    "moon",
    "weather",
    "profile",
    "mailing",
    "goodbye",
)
# * "group_mailing" is the /mailing command with another description
GROUP_CHAT_COMMANDS = (
    "help",
    "moon",
    "weather",
    "group_mailing",
    "unsubscribe_mailing",
)


async def set_default_commands_for_(bot: Bot) -> None:
    """Sets default bot commands for uk, en and ru languages."""
    await _set_commands_for_(
        bot, PRIVATE_CHAT_COMMANDS, BotCommandScopeAllPrivateChats()
    )
    await _set_commands_for_(
        bot, GROUP_CHAT_COMMANDS, BotCommandScopeAllGroupChats()
    )


async def _set_commands_for_(
    bot: Bot, commands: tuple, scope: BotCommandScope
) -> None:
    """Sets the given commands in every language for the given scope."""
    for language_code in LANGUAGE_CODES:
        await bot.set_my_commands(
            commands=get_commands_by_(commands, language_code),
            scope=scope,
            language_code=language_code,
        )


def get_commands_by_(commands: tuple, language_code: str) -> List[BotCommand]:
    """Returns the bot commands with descriptions in the given language."""
    return [
        BotCommand(
            command=name.replace("group_", "", 1),
            description=COMMANDS[name][language_code],
        )
        for name in commands
    ]
