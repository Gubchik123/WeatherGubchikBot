# WeatherGubchikBot V2

Telegram-бот [@WeatherGubchikBot](https://t.me/WeatherGubchikBot) — прогноз погоди в містах світу (парсинг сайтів-провайдерів **meteoprog** і **meteofor**), щоденна розсилка, фаза місяця, графік температури, inline-режим, робота в групах і каналах. Три мови: українська, англійська, російська.
Pet / CV-проєкт автора (Микита, GitHub `Gubchik123`), репозиторій публічний ([README.md](README.md), MIT).

Детальніше — що вміє бот і як влаштовані провайдери, розсилка, кеші: [.claude/docs/project.md](.claude/docs/project.md).

**Задачі:** [docs/tasks/README.md](docs/tasks/README.md) — дорожня карта, таблиці з порядком і статусами + ідеї. Кожна задача — окремий файл у `docs/tasks/` (порядок — тільки в таблиці). Беручи задачу — читай її файл; закінчивши — оновлюй статус. **Закрита задача — файл видаляємо** (рядок лишається), а що варто памʼятати — у `docs/decisions.md` і довідку.

**Рішення:** [docs/decisions.md](docs/decisions.md) — що вже вирішено і чому. Не пропонувати знову відкинуті варіанти без нової причини.

## Початок сесії

1. [docs/tasks/README.md](docs/tasks/README.md) — етап і задача 🟨 в роботі.
2. `git status` + `git log --oneline -10`.
3. Файл поточної задачі.

**⚠️ Перед початком будь-якої задачі** — коротко переказати її (мета, що буде зроблено, відкриті питання) і **спитати розробника, чи він прочитав файл задачі та чи є правки. Не починати роботу до явного підтвердження.**

Агенти (`.claude/agents/`, обидва на Sonnet; планування й обговорення — у головній сесії):
- **`coder`** — реалізує погоджену велику задачу за планом (фіча / фікс на кілька файлів); не комітить. Дрібне (1–3 файли) головна сесія робить сама.
- **`reviewer`** — лише читає: перевіряє незакомічені зміни за правилами цього файлу (баги, порядок роутерів, i18n і переклади, кеші CRUD, задачі розсилки, розбіжності доків із кодом) і повертає список 🔴 / 🟡 / 🟢. Перед `/commit` для всього, що більше за однорядкову правку.
- Агенти не бачать розмови й не говорять між собою: завдання для `coder` пишемо повністю, зауваження `reviewer` головна сесія повертає `coder` (до 2 кіл).
- Claude викликає їх сам за цими правилами. «Сам, без агентів» / «прожени ревʼюера» від розробника — важливіше за ці правила.

Команди: `/progress` — де ми зараз; `/next` — взяти наступну задачу (переказ → підтвердження → робота → ревʼю); `/commit` — закомітити зміни логічними комітами ([.claude/skills/](.claude/skills/)).

## Як працювати

- **Не вигадувати.** Не впевнений у поведінці сайту провайдера, у тому, що хоче розробник, чи в рішенні, яке важко відкотити (схема БД, id задач розсилки) — перепитай.
- **Простота понад усе.** Найпростіше рішення, яке закриває задачу; без нових сервісів і абстракцій «на майбутнє».
- **Парсинг ламається, коли провайдер міняє верстку** — це найчастіша причина правок. Перш ніж чинити, подивитись на актуальну сторінку (HTML / JSON-фрагменти), а не гадати за старим кодом; міняти лише модуль цього провайдера.
- **Після правки — перевірити, кого вона зачіпає.** Змінив функцію / поле / ключ FSM-даних → пошук по всіх, хто їх читає (хендлери з `handlers/users/` і `handlers/channels.py` / `handlers/inline.py` викликають одне й те саме, розсилка `utils/scheduler.py` — теж). Коротко у звіті: «зачіпає / ні».

## Мова

- Спілкування з розробником — російська / українська.
- **Бот — тримовний.** Тексти пишуться **англійською** прямо в коді в `_()` (msgid = англійський текст), переклади — `bot/locales/ua` і `bot/locales/ru` (`.po` → `.mo`). Новий / змінений текст → оновити **обидва** `.po` і перекомпілювати `.mo` ([.claude/docs/i18n.md](.claude/docs/i18n.md)).
- Коментарі, docstring-и, імена, коміти — англійською.

## Стек

- Python 3.14 (venv; `.python-version` — його ж бере Railway), aiogram 3.34 (`aiogram[i18n]`) — Router-и, FSM (MemoryStorage), middlewares
- SQLAlchemy 2 **async** (`AsyncSession`) + `asyncpg`, PostgreSQL. Усі запити до БД — `await`. `psycopg2-binary` — лише для Alembic (міграції синхронні)
- Alembic — міграції; застосовуються автоматично при старті бота
- APScheduler `AsyncIOScheduler` **у памʼяті** (без job store у БД) — одна задача розсилки кожні 15 хв (`utils/scheduler.py`)
- `requests` + `beautifulsoup4` / `lxml` + `user-agent` — парсинг провайдерів; `matplotlib` — графік температури; `emoji`, `pytz`, `python-dotenv`
- Деплой: **Railway** з гілки `master` (`Procfile` → `worker: python bot/run.py`), змінні оточення — Railway Variables. Гілка `origin/production` — стара (березень 2024), не використовується.

## Запуск

```bash
pip install -r requirements.txt
python bot/run.py     # з кореня репозиторію
```

`.env` (не в git, **не читати**): `BOT_TOKEN`, `ADMINS` (chat id через кому), `DATABASE_URL` (звичайний `postgresql://...`; URL для asyncpg бот будує сам — `ASYNC_DATABASE_URL`), `I18N_DOMAIN` (`messages`), `LOCALE` (`en`), `TIMEZONE` (`UTC`), `REQUEST_TIMEOUT` (`15` — секунд на відповідь сайту провайдера). Повний список — [bot/data/config.py](bot/data/config.py) (`.env.sample` немає — нову змінну описати там коментарем і сказати розробнику).

### Міграції БД

Команди — з кореня репозиторію (URL — з `DATABASE_URL`):

```bash
alembic revision --autogenerate -m "add something"   # після зміни models.py; назва — англійською
alembic upgrade head      # застосувати (бот і так робить це при старті)
alembic current           # поточна ревізія БД
alembic check             # чи збігаються моделі й БД
alembic downgrade -1      # відкотити останню
```

Згенеровану міграцію **завжди переглядати** перед комітом (autogenerate не так розуміє перейменування, не бачить деяких змін типів / дефолтів). Міграція комітиться разом зі зміною моделі. Назви FK у старій БД — стандартні PostgreSQL (`<таблиця>_<колонка>_fkey`), її створив ще `create_all`.

`python bot/run.py` кладе `bot/` у `sys.path`, тому **імпорти абсолютні відносно `bot/`**: `from data.config import ...`, `from utils.db.crud.user import ...`. Усередині пакетів handlers — відносні (`from ..menu import handle_menu`).

Перевіряти зміни — на **тестовому боті** зі своїм токеном і БД. Прод-токен локально не запускати: два процеси з одним токеном конфліктують на polling, а розсилка з локальної БД піде реальним людям.

## Структура (`bot/`)

| Шлях | Призначення |
|---|---|
| `run.py` | `Dispatcher`, `scheduler` (`get_scheduler()`), глобальний error handler (`WeatherProviderServerError` → «сервер провайдера недоступний», решта → `send_message_about_error`), `on_startup` (міграції `upgrade_db_to_head`, старт scheduler, роутери, middlewares, команди, сповіщення адмінів), `run_polling` |
| `bot.py` | Екземпляр `Bot` (parse_mode=HTML) і `I18n` |
| `data/config.py` | Змінні оточення й константи. `WEATHER_PROVIDERS` — **імена тек** у `utils/weather/`, `LANGUAGES` — `en` + імена тек у `locales/`, `MAILING_TIMES` — години розсилки |
| `data/countries.py`, `data/emojis.py` | Прапори країн, емодзі |
| `middlewares/` | `language.py` (`LanguageMiddleware`: мова з кнопки `btn_start_lang_*` / `btn_menu_lang_*`, далі з БД, далі з Telegram), `callback_query_timeout.py` (кнопка старша за 5 хв → «🕐», клавіатура знімається) |
| `handlers/__init__.py` | `handlers_router`: `inline` → `channels` → `admins` → `users` |
| `handlers/inline.py` | Inline-запит `мова провайдер місто період` → прогноз |
| `handlers/channels.py` | Команди `/<cmd>@bot` у групах і каналах → ті самі функції, що й у приваті (`send_help_message_to_`, `send_moon_phase_by_`, `handle_*_command_with_arguments`) |
| `handlers/admins/` | Команди адміна (`IsAdmin`): `users`, `channels`, `amailing` (`/amailing <chat_id>` — розсилка користувача), `search_logs`, `widget` (прототип віджетів: `/widget <аргументи /weather> [hourly]`, `/widget_check`, відповідь на `widget_query`) |
| `handlers/users/` | `commands/` (по файлу на команду) → `menu` → `profile/` → `mailing/` → `weather/` → `other` (catch-all, **завжди останній**) — порядок позначено `# !` |
| `handlers/users/weather/` | Пошук прогнозу (FSM `WeatherSearch`): місто → уточнення міста → період → `send.py` (текст + графік для кількох днів); `from_command.py` — `/weather` з аргументами (валідація — `utils/commands.py`, її ж використовує inline) |
| `handlers/users/mailing/` | Підписка (FSM `MailingSubscription`), меню, відписка, `update/` (місто, період, час, звук — FSM `MailingSetup`), `from_command.py` — `/mailing` з аргументами (повторна — замінює розсилку, користувач лишається). Лише записи в БД — задачу розсилки не чіпають |
| `handlers/users/profile/` | Мова, часовий пояс, погодинний прогноз, історія пошуку, провайдер (зараз прихований) |
| `keyboards/default/`, `keyboards/inline/` | Reply / inline клавіатури; `maker.py` — `make_keyboard`, `make_button` |
| `filters/` | `IsAdmin`, `IsPrivateChatType` |
| `states/` | FSM `StatesGroup`-и; `utils.py` — `get_state_class_by_` (клас стану за поточним FSM-контекстом; без стану — `MailingSetup`: спільні кроки без стану відкриваються лише з меню розсилки) |
| `utils/weather/` | Провайдери: `meteoprog/`, `meteofor/` — у кожного однаковий інтерфейс (`search.py` — `get_searched_data_with_`, `parsing` — `INFO`, `MAX_TEMPS` / `MIN_TEMPS`, `get_information_*`, `selected_info.py`). meteoprog: `parsing/` — пакет (`common`, `now`, `hourly`, `one_day`, `many_days`), повертає дані (`get_forecast_by_`), текст — `get_text_by_`; meteofor — старий `parsing.py` (зламаний, див. [meteofor](docs/tasks/meteofor.md)). Спільне — `forecast.py` (dataclass-и прогнозу), `render.py` (HTML-текст з них), `request.py` (запит з таймаутом, помилки сервера), `selected_info.py` (база), `emoji.py`, `graph.py` (PNG у памʼяті); `__init__.py` — `get_weather_provider_module_by_(name)` |
| `utils/db/` | `db.py` (async `engine`, `LocalSession` — `async_sessionmaker(expire_on_commit=False)`, `Base`, `add_commit_and_refresh`), `models.py` (`User`, `SearchLog`, `WeatherProviderInfo`, `Mailing`; FK на `users` — `ON DELETE / UPDATE CASCADE`), `crud/` (усе `async`, з кешами в памʼяті), `migrations.py` (`upgrade_db_to_head` — при старті; БД без `alembic_version`, створену ще `create_all`, спершу позначає ревізією `0001`) |
| `migrations/` | Alembic: `env.py` (URL з `DATABASE_URL`, `IGNORED_TABLES` — `apscheduler_jobs` не чіпає), `versions/` (конфіг — `alembic.ini` у корені) |
| `utils/scheduler.py` | `get_scheduler()` — scheduler у памʼяті з однією задачею `send_mailings` (хв 0, 15, 30, 45 UTC); `send_mailings(now)` — усі, у кого за **їхнім** поясом зараз `time_int:00` (вікно 15 хв), групує однакові прогнози (парсинг раз на групу), мова через `i18n.use_locale`, заблокував бота / «chat not found» → `delete_user_with_`, група стала супергрупою (`TelegramMigrateToChat`) → `move_user_to_` і повтор на новий id |
| `utils/widgets/` | HTML-віджети (Bot API 10.4, прототип): `weather.py` — віджет з даних прогнозу (`forecast.py`): дані — JSON у HTML, JS малює й перемикає вкладки локально; `get_widget_size` / `is_widget_size_ok` (≤ 32 KB, ≤ 4 KB після zlib 9); `check.py` — діагностичний віджет |
| `utils/` | `commands.py` (аргументи `/weather`, `/mailing`, inline → дані пошуку або ключ помилки + тексти помилок), `mailing.py` (`subscribe_or_update_mailing_by_` — `/mailing` з аргументами), `admins.py` (`send_to_admins` — основним `bot`, старт), `error.py` (помилка → адмінам + `traceback.txt`, користувачу — повідомлення), `bot_commands.py` (меню команд uk/en/ru), `decorators.py` (`command_argument_required`, `before_handler_clear_state`), `services.py`, `mock_user.py`, `logging.py` |
| `locales/` | `messages.pot`, `ua/` і `ru/` → `LC_MESSAGES/messages.po` + `.mo` |

## Конвенції коду

- **Хендлери — тонкі**, логіка парсингу / БД — у `utils/`. Файл понад ~300 рядків або функція понад ~50 — розбити.
- **Один модуль — один `router = Router()`**, збираються в `__init__.py` пакета через `include_routers(...)`. Порядок важливий: команди → конкретні хендлери → `other`. Місця, де порядок важливий, позначати `# ! ...`.
- Хендлери: `async def handle_<what>(...)` + docstring одним рядком (`"""Handles the /start command."""`). Хендлери, що скидають стан, — з `@before_handler_clear_state` (і приймають `**kwargs`: декоратор передає `state`, `i18n`). Логіку, потрібну ще й у групах / каналах, — в окрему функцію (як `send_help_message_to_`), а не викликати хендлер руками.
- Функції з прийменником у кінці закінчуються на `_`: `get_user_by_(chat_id)`, `notify_admins_on_startup_of_(bot)`.
- Callback data — рядки з префіксом `btn_` (`"btn_menu_lang_ua"`).
- Type hints + docstring для всіх функцій; black-подібне форматування (~79 символів). Повідомлення — HTML (`<b>`, `<code>`, `<blockquote>`), не Markdown.
- Нова змінна оточення → `data/config.py` (`os.getenv("NAME", "default")`), без хардкоду токенів / id.

## Важливо

- **Кеші CRUD.** `users_cache`, `mailings_cache` (`utils/db/crud/`) живуть у памʼяті процесу. Змінювати користувачів / розсилки — тільки через функції CRUD (вони оновлюють кеш); зміна напряму в БД без перезапуску бота не буде видна.
- **Розсилка — одна задача в памʼяті**, яка щоразу читає `mailing` + `users` з БД. Зміна часу, поясу, підписка / відписка — лише запис у БД (нічого не переплановувати). Пропущений запуск (бот лежав рівно в цей момент) не досилається. Таблиця `apscheduler_jobs` на проді — лишок старої схеми, бот її не читає.
- **Схема БД — тільки через Alembic** (ніяких `create_all` і ручних SQL), див. «Міграції БД».
- **Провайдери визначаються за іменами тек** у `utils/weather/` (`WEATHER_PROVIDERS`), мови — за теками в `locales/`. Нова тека там = новий провайдер / мова в `/help`, `/weather` і валідації.
- Код локалі — **`ua`** (тека й callback `btn_*_lang_ua`), хоча Telegram-команди в `bot_commands.py` ставляться з `language_code="uk"`. Не змішувати.
- Синхронні `requests` (парсинг) блокують event loop — для поточного навантаження ок (є таймаут `REQUEST_TIMEOUT`); не виносити парсинг у потоки: `INFO` провайдера — глобальний стан, паралельно перетреться. БД — async, кожен виклик CRUD — `await`.
- `bot/tests.py` (у `.gitignore`) — **не тести**, а локальні скрипти розробника. Не чіпати без прохання.
- **Перевірки — [checks/](checks/README.md)** (pytest немає): сценарії на справжньому `Dispatcher` з фейковим Telegram і тестовою PostgreSQL (`bash checks/run.sh`; локально — `CHECK_PG=postgresql://postgres@localhost:<порт>`). Після зміни поведінки — прогнати й дописати сценарій; рефакторинг парсингу — `checks/parse_snapshot.py` (тексти до / після байт у байт). Плюс — що перевірити руками на тестовому боті.
- Не комітити `.env`, `traceback.txt`, `weather_temperature_graph.png`, `babel.md`, `venv/` (вже в `.gitignore`).

## Git

- Гілка `master` (`origin/production` — застаріла). Коміти — англійською, наказовий спосіб, з великої літери, без префіксів: `Add ...`, `Fix ...`, `Update ...`, `Refactor ...`.
- Повні правила — скіл [.claude/skills/commit/SKILL.md](.claude/skills/commit/SKILL.md) (`/commit`). `CLAUDE.md` і `.claude/` комітяться окремо від коду бота.
- **`git push` — тільки коли розробник прямо просить** (Railway деплоїть `master` одразу на прод); `--force` — ніколи.
- Без `Co-Authored-By` та інших трейлерів про Claude / AI у комітах.
