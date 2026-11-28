# aiogram-upgrade — aiogram 3.4.1 → 3.34

## Мета

Нові можливості Bot API — HTML-віджети (Bot API 10.4, aiogram ≥ 3.32), rich messages (Bot API 10.1, aiogram ≥ 3.29) — і актуальні виправлення. Без цього [weather-widget](weather-widget.md) не зробити.

## Що буде зроблено

1. `requirements.txt`: `aiogram[i18n]==3.34.*` (мінімум Python 3.11 — як у нас, `.python-version` з [quick-fixes](quick-fixes.md)); оновити залежності, що тягне aiogram (pydantic ≥ 2.8).
2. Пройти changelog **усіх** версій 3.5–3.34 (https://docs.aiogram.dev/en/latest/changelog.html) і виписати сюди, що зачіпає наш код. Уже відомо (переказ changelog, перевірити):
   - 3.34: `Bot.me()` / `get_me()` повертають `BotFullInfo`, а не `User` — анотації й використання (`bot_me.username`) у `send.py`, `channels.py`, `scheduler.py`; `CallbackQuery` може мати `inline_message_id` замість `message` (залежить від `callback_query_mode` у `setMySettings`, за замовчуванням — як раніше?) — `CallbackQueryTimeoutMiddleware` і всі `callback_query.message...`.
   - 3.33: кореневі фільтри `dp.update.filter(...)` тепер діють; фільтри, що повертають awaitable, — `TypeError`.
   - 3.32: `aiogram.utils.i18n` хелпери більше не кидають `LookupError` з підкласом `I18n` — перевірити `utils/error.py:get_user_error_message` (ловить `LookupError`).
   - 3.27: `CommandStart(deep_link=...)` — дефолт `None`.
   - 3.31: `parse_mode` / `DefaultBotProperties` застосовуються до більшої кількості методів — перевірити, чи не зʼявилось подвійного HTML-екранування / помилок у `answer_photo` тощо.
3. Виправити все, що зламалось; прибрати застарілі імпорти (deprecation warnings у логах при старті).

## Відкриті питання

- Оновлювати одразу до 3.34 чи поетапно (3.29 → 3.32 → 3.34) з перевіркою на тестовому боті між кроками? Рекомендую одразу, але з повним проходом changelog (пункт 2).
- Розділи changelog 3.5–3.17 ще не прочитані — там можуть бути інші несумісності.

## Готово, коли

- Бот стартує без помилок і deprecation warnings.
- На тестовому боті пройдено: `/start` нового користувача з вибором мови, меню, пошук погоди (усі періоди, погодинний, номер дня), профіль (мова, пояс, історія), підписка / зміна / відписка розсилки, команди в групі й каналі, inline-запит, адмінські команди, стара кнопка (> 5 хв).
