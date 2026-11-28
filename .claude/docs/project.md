# WeatherGubchikBot V2 — що вміє бот і як це влаштовано

## Для користувача

| Команда | Що робить |
|---|---|
| `/start` | Реєстрація (новий користувач → вибір мови UA / EN / RU, адмінам — «🆕👤»), далі привітання й меню |
| `/menu` | Головне меню (reply-клавіатура) |
| `/weather` | Пошук прогнозу: місто → (уточнення, якщо збігів кілька) → період. З аргументами: `/weather <мова> <провайдер> <місто> <період>` — одразу прогноз |
| `/moon [ДД.ММ.РРРР]` | Фаза місяця |
| `/profile` | Мова, часовий пояс, погодинний прогноз (вкл / викл), історія пошуку; вибір провайдера зараз закоментовано |
| `/mailing` | Меню розсилки / підписка. З аргументами: `... <місто> <період> <час> <звук>` |
| `/help` | Правила й контакти автора |
| `/goodbye` | Призупинити роботу з ботом |

Періоди: зараз, сьогодні, завтра, тиждень, два тижні, а також номер дня. Для кількох днів — ще й графік температури (`utils/weather/graph.py`, файл `weather_temperature_graph.png`).

**Групи й канали:** `/help`, `/moon`, `/weather`, `/mailing`, `/unsubscribe_mailing` з `@імʼя_бота` (`handlers/channels.py`). Чат групи / каналу зберігається як `User` з відʼємним `chat_id`.

**Inline:** `@бот <мова> <провайдер> <місто> <період>` — та сама валідація, що й у `/weather` з аргументами.

## Для адміна (`ADMINS`)

`/users`, `/users_count`, `/mailing_users`, `/mailing_users_count`, `/all`, `/all_count`, `/user <chat_id>`, `/channels`, `/channels_count`, `/amailing <chat_id>` (розсилка користувача: місто, час, період, звук), `/user_search_logs`, `/jobs`, `/jobs_count`, `/job`.
Адмінам також приходять: старт бота, нові користувачі й підписки, прогнози з команд / inline, помилки (текст + `traceback.txt`; однакові повідомлення підряд не дублюються).

## Провайдери погоди

- `utils/weather/meteoprog/` і `utils/weather/meteofor/` — однаковий інтерфейс, тож хендлери працюють з модулем, який повертає `get_weather_provider_module_by_(user.weather_provider)`.
  - `search.py` → `get_searched_data_with_(city, lang)` → `(result, is_match_100)`: точний збіг — URL-частина міста; кілька — список для вибору; нічого — порожньо.
  - `parsing.py` → `INFO` (обраний запит, `SelectedInfo`), `get_information_about_weather_by_(data)` і `get_information_for_now / _about_one_day / _about_many_days`, `MAX_TEMPS` / `MIN_TEMPS` для графіка.
- `utils/weather/request.py`: `get_soup_by_` (сторінка), `get_fragment_soup_by_` (JSON-фрагмент `{"content": "<html>"}` — meteoprog після редизайну довантажує частину даних так, через `data-rest-url`); 410 → запасний URL; 5xx → `WeatherProviderServerError` (користувачу пропонується інший провайдер), інше не-ОК → `InvalidResponse`.
- Мова сторінки — через cookie `default_lang`.
- `INFO` — **модульний глобальний стан**: між встановленням і читанням не має бути `await`, інакше паралельні запити перетруться.

## Розсилка

1. Підписка (`handlers/users/mailing/subscribe.py`, `from_command.py`): `Mailing` + `WeatherProviderInfo` (місто / період / тип провайдера, спільний для однакових запитів) і задача APScheduler `cron` на `hour=time_int` у часовому поясі користувача, id `mailing-<chat_id>`.
2. Зміна часу / часового поясу → `job.reschedule(...)`; відписка → `scheduler.remove_job`.
3. `utils/scheduler.py:send_mailing` — окремий `Bot` на кожну відправку, «📨», прогноз мовою користувача; `TelegramForbiddenError` → користувача видалено з БД; помилка провайдера / інша — адмінам, користувачу — коротке повідомлення.

## БД (`utils/db/models.py`)

- `User` — `chat_id` (PK; < 0 для груп / каналів), `username`, `full_name`, `locale`, `timezone`, `weather_provider`, `hourly`, `created`.
- `SearchLog` — історія міст користувача (місто, мова, лічильник) — кнопки останніх міст у пошуку.
- `WeatherProviderInfo` — місто / час / тип для розсилки.
- `Mailing` — PK = `users.chat_id`, `mute`, `city` (назва для показу), `time_int`, `time_title`, FK на `WeatherProviderInfo`.
- `apscheduler_jobs` — таблиця APScheduler.
