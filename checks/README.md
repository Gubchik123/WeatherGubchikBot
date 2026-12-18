# Перевірки без Telegram

Сценарії проганяють справжній `Dispatcher` і роутери бота, але:

- **Telegram підмінений** (`tg.py`): запити Bot API записуються в `T.calls`, у мережу нічого не йде, токен — фейковий;
- **БД — тестова PostgreSQL**: `run.sh` створює `weather_check_prodlike` (схема й дані як у старого проду: до Alembic, FK без `CASCADE`) і перед кожним сценарієм — її копію `weather_check` (бот при старті сам проганяє міграції);
- **сторінки провайдерів кешуються** в `checks/.cache/http/` (перший запуск ходить на meteoprog, далі — з кешу; `HTTP_MODE=replay` — лише кеш).

```bash
bash checks/run.sh                      # усі сценарії
bash checks/run.sh scenario_mailing     # один
CHECK_PG=postgresql://postgres@localhost:55432 PG_BIN="/c/Program Files/PostgreSQL/14/bin" bash checks/run.sh
CHECK_PY=/path/to/other/venv/Scripts/python.exe bash checks/run.sh   # інший venv (за замовчуванням — venv/)
PGPASSWORD=... CHECK_PG=postgresql://postgres@localhost:5432 bash checks/run.sh   # сервер з паролем (не в CHECK_PG: без нього dropdb мовчки чекає вводу)
```

| Сценарій | Що перевіряє |
|---|---|
| `scenario_basic` | `/start` і мова, пошук погоди (сьогодні, тиждень з графіком, номер дня), `/weather` з аргументами, стара кнопка, `/moon`, підписка на розсилку (місто текстом, «Повторити введення»), недоступний провайдер |
| `scenario_mailing` | Розсилка: хто отримує о котрій (пояси +2 / +3 влітку / +5:30 / UTC), без дублів, групування однакових прогнозів, заблокував бота, помилка парсингу, `/mailing` з аргументами двічі, зміна поясу / часу, відписка, група стала супергрупою (розсилка, службове повідомлення, новий id уже є), «chat not found» |
| `scenario_handlers` | Команди в групах (`/help@`, `/moon@`, `/weather@`, `/mailing@`, `/unsubscribe_mailing@`), inline-запит, адмінські команди, історія пошуку |
| `scenario_widget` | Прототип віджетів (лише адмін): `/widget` для всіх видів прогнозу (розмір ≤ 4 KB стиснуто, є підпис), `/widget_check`, відповідь на `widget_query` |

`parse_snapshot.py` — для рефакторингу парсингу: `record before.json` до змін, `replay after.json` після, `cmp` — тексти мають збігтися байт у байт (на тих самих закешованих сторінках).

`widget_preview.py` — розміри віджетів на закешованих сторінках (4 міста × усі періоди) і сторінки для браузера `checks/.cache/widgets/<випадок>.html` (світла й темна тема поруч, бульбашка 360 px; кольори тем приблизні). Справжній вигляд — лише в застосунках Telegram.

Не запускати з прод-`DATABASE_URL`: `seed_prodlike.py` відмовляється, якщо в назві БД немає «test» / «check».
