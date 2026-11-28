# async-db — асинхронна робота з БД

## Мета

Не блокувати event loop: зараз усі запити до БД — синхронні (`psycopg2`, `LocalSession`), і кожен хендлер чекає БД, зупиняючи обробку інших апдейтів (TODO в `utils/db/db.py`).

## Що буде зроблено

1. `sqlalchemy[asyncio]` + `asyncpg`; `create_async_engine`, `async_sessionmaker` в `utils/db/db.py` (URL `postgresql+asyncpg://...` — перетворювати з `DATABASE_URL`).
2. Усі функції `utils/db/crud/` → `async def` з `select(...)` замість `session.query(...)`; кеші `users_cache` / `mailings_cache` лишаються.
3. Усі виклики CRUD → `await` (хендлери, `middlewares/language.py`, `utils/scheduler.py`, `utils/error.py`, `handlers/channels.py`, `handlers/inline.py`).
4. Lazy-звʼязки (`user.mailing`, `mailing.weather_provider_info`, `search_logs` з `lazy="dynamic"`) в async не працюють без явного завантаження → `selectinload` / `joinedload` або окремі запити.
5. Alembic `env.py` — async-варіант (якщо [alembic-migrations](alembic-migrations.md) вже зроблено).

## Відкриті питання

- Робити після міграцій (рекомендовано — тоді є безпечний спосіб змінювати схему, якщо знадобиться)?
- `psycopg2` після [single-mailing-job](single-mailing-job.md) більше нікому не потрібен (job store в БД немає) — прибрати з `requirements.txt`.

## Готово, коли

- У коді бота немає sync-сесій (крім job store), усі хендлери працюють, розсилка надсилається за розкладом.
- Перевірено на тестовому боті: `/start` нового користувача, пошук погоди, підписка / зміна часу / відписка, `/profile` (мова, часовий пояс), адмінські `/users`, `/user`.
