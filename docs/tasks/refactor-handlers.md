# refactor-handlers — тонкі хендлери, без дублів у CRUD

## Мета

Привести хендлери до правила «у `handlers/` — лише хендлери й фільтри, логіка — в `utils/`» і прибрати крихкі місця, через які кожна правка зачіпає несподівані файли.

## Що буде зроблено

1. **Валідація аргументів команд** — `is_weather_command_arguments_valid_`, `_get_weather_error_message_by_` (`handlers/users/weather/from_command.py`) і `_is_command_arguments_valid_`, `_get_mailing_error_message_by_` (`handlers/users/mailing/from_command.py`) → `utils/commands/weather_args.py`, `mailing_args.py` (публічні імена). `handlers/inline.py` перестає імпортувати приватну функцію з хендлера.
2. **`handlers/channels.py`** — зараз викликає хендлери приватних команд руками з `state=None, i18n=None`, через що всі вони мусять приймати `**kwargs`. Винести суть кожної команди (`help`, `moon`, `weather` з аргументами, `mailing` з аргументами, відписка) у функції з явними параметрами й викликати їх з обох місць; `before_handler_clear_state` лишається лише на справжніх хендлерах.
3. **CRUD `search_log`**: видалити невикористану `get_last_4_search_cities_by_`; `get_last_search_cities_by_` і `get_all_user_search_logs_by_` — один запит (одна функція повертає `SearchLog`, міста беруться з неї); `create_search_log` — звичайна функція (зараз `async`, але всередині синхронна — `create_task` нічого не дає).
4. **`utils/admins.py:send_to_admins`** — використовувати основний `bot` замість нового `Bot` (нова aiohttp-сесія) на кожне повідомлення; `temp_bot` лишити лише там, де без нього ніяк (після [single-mailing-job](single-mailing-job.md) — ніде). Перевірити циклічні імпорти.
5. `bot.get_me()` на кожен прогноз (`send.py`, `channels.py`, `scheduler.py`) → `await bot.me()` (кешується).
6. `states/utils.py:get_state_class_by_` — повертає `MailingSetup` за замовчуванням («завжди перший і останній») — зробити явним (параметр або окремі функції), щоб новий стан не потрапляв туди випадково.

## Відкриті питання

- Робити до чи після [async-db](async-db.md)? Рекомендую **до**: менше місць, де треба додавати `await`.

## Готово, коли

- `handlers/` не містить парсингу аргументів і роботи з БД напряму; немає імпортів приватних (`_...`) функцій між модулями.
- Перевірено на тестовому боті: `/weather` і `/mailing` з аргументами в приваті, в групі й каналі (`/weather@bot ...`), inline-запит, `/unsubscribe_mailing@bot`, історія пошуку в профілі (показ і видалення), адмінське `/user_search_logs`.
