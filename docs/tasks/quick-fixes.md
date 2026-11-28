# quick-fixes — дрібні помилки, які варто виправити першими

## Мета

Закрити помилки, що можуть «покласти» бота або дати користувачу неправильний результат, — кожна правка невелика й незалежна.

## Що буде зроблено

1. **Таймаут запитів** — `utils/weather/request.py:_get_response_from_`: `requests.get(..., timeout=...)` (напр. 15 с; константа в `data/config.py`). Зараз зависання сайту провайдера блокує весь бот (синхронний виклик в event loop). Таймаут → `WeatherProviderServerError` (користувачу — «сервер провайдера недоступний»), не загальна помилка. Те саме для `/moon` (`moongiant.com`, через той самий `get_soup_by_`).
2. **Гонка `INFO` / температур** — `handlers/users/weather/send.py:send_weather_forecast_with_`: `INFO.about_many_days`, `MAX_TEMPS`, `MIN_TEMPS` читаються після `await message.answer` — паралельний запит іншого користувача їх перезапише. Зберегти копії (`dict(...)`) одразу після парсингу, до першого `await`. Перевірити те саме в `handlers/inline.py` і `error_place` з `INFO.__dict__`.
3. **Графік** — `utils/weather/graph.py`: `plt.close(figure)` (зараз кожен графік лишається в памʼяті), генерувати в `BytesIO` і надсилати `BufferedInputFile` замість спільного файлу `weather_temperature_graph.png` (два користувачі одночасно → чужий графік). Прибрати файл з `.gitignore`, якщо більше не створюється.
4. **Старі кнопки** — `middlewares/callback_query_timeout.py`: `edit_reply_markup(reply_markup=None)` замість `edit_text(message.text, ...)` (зараз зникає HTML-форматування, на повідомленні з фото — помилка); помилки Telegram (`message is not modified`, повідомлення видалене) — ігнорувати. Виправити docstring-и (скопійовані з `SchedulerMiddleware`).
5. **`User.created`** — `utils/db/models.py`: `default=lambda: datetime.now(tz(DEFAULT_TIMEZONE))` замість значення, обчисленого один раз при імпорті.
6. **`.python-version`** з `3.11` у корені — щоб Railway (Railpack / Nixpacks) не поставив новіший Python, на якому `matplotlib==3.7.5` не збирається.

## Відкриті питання

- Таймаут — 15 с ок? (meteoprog довантажує кілька JSON-фрагментів послідовно — загальний час може бути до кількох таймаутів.)
- Яку версію Python зараз ставить Railway (видно в логах збірки)? Якщо не 3.11 — після `.python-version` перевірити збірку.

## Готово, коли

- Усе вище зроблено, `py_compile` чистий.
- Перевірено на тестовому боті: прогноз на тиждень з графіком (два користувачі майже одночасно — у кожного свій графік), «зараз», `/moon`, натискання кнопки старше 5 хв (форматування лишилось), новий користувач → правильна дата в `/user`.
