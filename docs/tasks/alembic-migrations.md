# alembic-migrations — міграції БД через Alembic

## Мета

Змінювати схему БД безпечно: зараз таблиці створює `Base.metadata.create_all` у `run.py:on_startup`, і нова колонка в існуючій таблиці на проді сама не зʼявиться (потрібен ручний `ALTER TABLE`).

## Що буде зроблено

1. `alembic` у `requirements.txt`; `alembic.ini` у корені, `bot/migrations/` (`env.py`, `versions/`). `env.py` бере URL з `data.config.SQLALCHEMY_DATABASE_URL` і `target_metadata = Base.metadata`.
2. Після [single-mailing-job](single-mailing-job.md) таблиці `apscheduler_jobs` уже немає — нічого виключати не треба. Якщо її на проді ще не видалили — `include_object` в `env.py`, щоб autogenerate її не чіпав.
3. Базова міграція `initial schema` — поточні `users`, `search_logs`, `weather_provider_info`, `mailing` один в один як у `models.py` (переглянути руками й звірити зі схемою прод-БД).
4. `utils/db/migrations.py` — `upgrade_db_to_head()` (Alembic API); `run.py` викликає його замість `create_all` при старті.
5. Прод: існуючі таблиці вже є → **один раз `alembic stamp head`** на проді перед першим деплоєм (інакше базова міграція спробує створити таблиці й упаде). Нова / порожня БД → просто `upgrade head`.
6. **Перша міграція після базової — каскадне видалення.** `SearchLog.user_id` і `Mailing.id_user_id` — без `ondelete="CASCADE"`, а звʼязок `User.search_logs` має `passive_deletes=True` (SQLAlchemy сам дітей не видаляє) → видалення користувача з історією пошуку чи розсилкою, найімовірніше, падає на FK (а воно відбувається, коли користувач заблокував бота). Перед цим — подивитись на проді, які FK насправді (`\d search_logs`, `\d mailing`) і чи є «завислі» користувачі, яких не вдалось видалити. `ondelete="CASCADE"` у моделях + міграція, що перестворює FK.
7. `CLAUDE.md`: розділ «Міграції БД» (команди, «autogenerate завжди переглядати», міграція комітиться разом зі зміною `models.py`), прибрати «міграцій немає».

## Відкриті питання

- Прод — Railway (`master`). `stamp` руками через `railway run` / `railway ssh` чи автоматично при старті: «таблиці є, `alembic_version` немає → stamp базової ревізії» (тоді нічого не треба робити руками перед деплоєм)?
- Чи збігається прод-схема з `models.py` (довжини `String`, nullable, унікальність `username`)? Перед базовою міграцією — подивитися схему на проді (`\d users` тощо).
- `Mailing.last_sent_date` (досилання пропущеної розсилки після рестарту) — якщо вирішили робити в [single-mailing-job](single-mailing-job.md), це буде перша міграція після базової.

## Готово, коли

- На чистій БД `python bot/run.py` створює всі таблиці через Alembic, `create_all` у коді немає.
- На копії прод-БД після `stamp` бот стартує без помилок, розсилка працює.
- `alembic revision --autogenerate` одразу після базової міграції дає порожню міграцію (схема = моделі).
