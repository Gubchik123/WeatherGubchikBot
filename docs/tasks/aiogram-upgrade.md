# aiogram-upgrade — aiogram 3.4.1 → 3.34

## Мета

Нові можливості Bot API — HTML-віджети (Bot API 10.4, aiogram ≥ 3.32), rich messages (Bot API 10.1, aiogram ≥ 3.29) — і актуальні виправлення. Без цього [weather-widget](weather-widget.md) не зробити.

## Що буде зроблено

1. `requirements.txt`: `aiogram[i18n]==3.34.*` (мінімум Python 3.11 — як у нас, `.python-version` уже є); оновити залежності, що тягне aiogram (pydantic ≥ 2.8).
2. Пройти changelog **усіх** версій 3.5–3.34 (https://docs.aiogram.dev/en/latest/changelog.html) і виписати сюди, що зачіпає наш код. Уже відомо (переказ changelog, перевірити):
   - 3.34: `Bot.me()` / `get_me()` повертають `BotFullInfo`, а не `User` — анотації й використання (`bot_me.username`) у `send.py`, `channels.py`, `scheduler.py`; `CallbackQuery` може мати `inline_message_id` замість `message` (залежить від `callback_query_mode` у `setMySettings`, за замовчуванням — як раніше?) — `CallbackQueryTimeoutMiddleware` і всі `callback_query.message...`.
   - 3.33: кореневі фільтри `dp.update.filter(...)` тепер діють; фільтри, що повертають awaitable, — `TypeError`.
   - 3.32: `aiogram.utils.i18n` хелпери більше не кидають `LookupError` з підкласом `I18n` — перевірити `utils/error.py:get_user_error_message` (ловить `LookupError`).
   - 3.27: `CommandStart(deep_link=...)` — дефолт `None`.
   - 3.31: `parse_mode` / `DefaultBotProperties` застосовуються до більшої кількості методів — перевірити, чи не зʼявилось подвійного HTML-екранування / помилок у `answer_photo` тощо.
3. Виправити все, що зламалось; прибрати застарілі імпорти (deprecation warnings у логах при старті).

## Стан (30.11.2026)

Зроблено: `aiogram[i18n]==3.34.0` (тягне pydantic 2.14, aiohttp 3.14). Код бота **правити не довелось** — 57 перевірок `checks/` проходять, deprecation-попереджень від aiogram немає (`PYTHONWARNINGS=default`).

**⚠️ Python:** на 3.11.4 (локальний venv розробника) aiogram 3.34 падає при імпорті — `TypeError: unhashable type: 'FailFast'` у `typing` (баг старого 3.11, від версії pydantic не залежить). На 3.11.18 працює. Локально — перестворити venv на свіжому 3.11; Railway за `.python-version` = `3.11` бере свіжий.

Changelog 3.5–3.34 пройдено; що могло зачепити й чому ні:
- 3.7: `Bot(parse_mode=...)` прибрано — у нас уже `DefaultBotProperties`.
- 3.34: `bot.me()` → `BotFullInfo` — використовуємо лише `.username` (`send.py`, `channels.py`, `help.py`, `scheduler.py`), анотацій `User` немає. `CallbackQuery.inline_message_id` замість `message` — лише якщо ввімкнути `callback_query_mode` у `set_my_settings`, ми не вмикаємо.
- 3.33: фільтри, що повертають awaitable, → `TypeError` — `IsAdmin` / `IsPrivateChatType` з `async def __call__`, лямбда-фільтрів немає; `dp.update.filter` не використовуємо; `CallbackData` не використовуємо.
- 3.32: enum-и стали `StrEnum` — f-рядок дає значення (`private`), як і раніше з рядковим `chat.type` в адмінських повідомленнях.
- `CallbackQuery.message` може бути `InaccessibleMessage` (видалене / дуже старе, `date=0`; так було й у 3.4.1) — `CallbackQueryTimeoutMiddleware` тепер лише відповідає «🕐» замість `edit_reply_markup` (якого в нього немає).
- 3.11 `reply_to_message_id`, 3.17 `hide_url`, 3.27 `CommandStart`, 3.30–3.31 `receiver_user_id` — не використовуємо.
- i18n (`I18n`, `SimpleI18nMiddleware`, `LookupError`) — змін, що нас зачіпають, немає.

Віджети (3.32+, Bot API 10.4): `bot.send_widget(chat_id, html, width, height, chat_data, public_data, caption, allow_queries, ...)`, `edit_message_widget_data`, `answer_widget_query`; оновлення `widget_query` (див. [widget-spike](widget-spike.md)).

## Відкриті питання

- ~~Одразу чи поетапно~~ — одразу (розробник, 30.11.2026).
- Перевірити на тестовому боті (пункт «Готово, коли»).

## Готово, коли

- Бот стартує без помилок і deprecation warnings.
- На тестовому боті пройдено: `/start` нового користувача з вибором мови, меню, пошук погоди (усі періоди, погодинний, номер дня), профіль (мова, пояс, історія), підписка / зміна / відписка розсилки, команди в групі й каналі, inline-запит, адмінські команди, стара кнопка (> 5 хв).
