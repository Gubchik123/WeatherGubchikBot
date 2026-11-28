# single-mailing-job — одна задача розсилки в памʼяті замість задачі на кожного

## Мета

Прибрати по одній задачі APScheduler на підписника (`mailing-<chat_id>` у `apscheduler_jobs`): час і пояс зараз дублюються в БД і в тригері задачі, кожна зміна часу / поясу / відписка мусить їх синхронізувати, і вже є розбіжності (див. «Помилки, які зникнуть»). Натомість — одна задача в памʼяті, яка сама вибирає, кому зараз надсилати.

## Що буде зроблено

1. `run.py`: `AsyncIOScheduler` **без job store** (MemoryJobStore за замовчуванням); при старті — одна задача `cron`, `minute="0,15,30,45"`, `timezone="UTC"` (крок 15 хв — бо є пояси +5:30, +5:45, +3:30 тощо).
2. `utils/db/crud/mailing.py`: `get_mailings_to_send_now()` — розсилки, у яких за місцевим часом користувача зараз `time_int:00`:
   ```sql
   EXTRACT(HOUR   FROM now() AT TIME ZONE users.timezone) = mailing.time_int
   AND EXTRACT(MINUTE FROM now() AT TIME ZONE users.timezone) < 15
   ```
   (Postgres знає ті самі IANA-назви, що й pytz; літній / зимовий час — автоматично.)
3. `utils/scheduler.py`: `send_mailings()` — бере список, **групує за `(weather_provider_info_id, provider, locale, hourly)`**, парсить прогноз раз на групу й надсилає всім у групі (по одному, з невеликою паузою — ліміти Telegram ~30 повідомлень / с). Один `Bot` на весь прохід (не тимчасовий на кожного). Обробка помилок — як зараз у `send_mailing`: `TelegramForbiddenError` → видалити користувача, помилка провайдера / інша — адмінам (раз на групу, не на кожного), користувачу — коротке повідомлення.
4. Прибрати `add_job` / `reschedule` / `remove_job` з: `handlers/users/mailing/subscribe.py`, `mailing/from_command.py`, `mailing/unsubscribe.py`, `mailing/update/time.py`, `profile/timezone.py` — лишається тільки зміна в БД через CRUD. `SchedulerMiddleware` і параметр `scheduler` у хендлерах — прибрати, де більше не потрібен (обережно з `handlers/channels.py` і `utils/decorators.py`, які його передають).
5. Адмінські `/jobs`, `/jobs_count`, `/job` (`handlers/admins/scheduler.py`) — замінити на щось корисне для нової схеми (напр. `/mailing_now` — скільки розсилок у найближчі години) або прибрати; `/mailing_users_count` лишається.
6. `data/config.py`: прибрати `SCHEDULER_DATABASE_URL`; на Railway — прибрати змінну, якщо задана.
7. Після деплою на проді — `DROP TABLE apscheduler_jobs` (руками, коли переконались, що розсилка йде).
8. **Повторний `/mailing` з аргументами** (`handlers/users/mailing/from_command.py:_subscribe_or_update_mailing_` → `_remove_user_and_mailing_with_`) зараз **видаляє користувача** й створює заново — губляться мова, пояс, `hourly`, дата реєстрації, історія пошуку. Замінити на оновлення наявної розсилки (`update_mailing_with_` / `update_mailing_city` / `update_mailing_period`) або видалення лише `Mailing`.
9. `CLAUDE.md`, `.claude/docs/project.md`: розділ про розсилку й рядок «задачі розсилки зберігаються в БД» — переписати.

## Помилки, які зникнуть

- `profile/timezone.py` — при зміні поясу задача переплановувалась на `minute=30` (розсилка на пів години пізніше).
- `mailing/from_command.py` — `/mailing` з аргументами ставив задачу в `DEFAULT_TIMEZONE`, а не в поясі користувача.

## Відкриті питання

- Пропущений прохід (деплой / рестарт рівно о :00) — раніше ловив `misfire_grace_time` 15 хв. Приймаємо втрату чи додаємо `Mailing.last_sent_date` і при старті досилаємо тим, хто сьогодні ще не отримав? (Нова колонка → потребує `ALTER TABLE`, міграцій ще немає — можна зробити пізніше разом з [alembic-migrations](alembic-migrations.md).)
- Групи й канали (відʼємний `chat_id`) — `timezone` у них є в `users`? Перевірити, що запит їх теж бере.
- Парсинг синхронний (`requests`) і блокує loop: на великій групі розсилок бот підвисатиме на кілька секунд кожні 15 хв. Прийнятно зараз чи винести парсинг у `asyncio.to_thread` (обережно: `INFO` — глобальний стан модуля провайдера, паралельно не можна)?

## Готово, коли

- У коді немає `add_job` / `reschedule` / `remove_job` для розсилки й `SQLAlchemyJobStore`.
- На тестовому боті: підписка на найближчу годину приходить вчасно; зміна часу й поясу (зокрема пояс з +5:30) діє без перезапуску; відписка — більше не приходить; заблокував бота → користувача видалено.
- Двоє користувачів з однаковим містом і періодом — сайт провайдера парситься один раз (видно в логах).
