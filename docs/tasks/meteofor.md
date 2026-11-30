# meteofor — чинити чи видаляти

## Мета

Вирішити долю другого провайдера (виділено з refactor-parsing, закритої 30.11.2026).

## Стан

**meteofor зламаний** (перевірено 30.11.2026): en (meteofor.com) віддає 403 (Cloudflare); ua / ru — «зараз», тиждень, два тижні падають з `AttributeError`, працюють лише «сьогодні» й «завтра». Вибір провайдера користувачем прихований, код не чіпали з 10.2024 (крім таймауту пошуку).

## Що буде зроблено

- **Видалити** (рекомендація): `utils/weather/meteofor/` → `WEATHER_PROVIDERS` = лише meteoprog; міграція `UPDATE users SET weather_provider = 'meteoprog' WHERE weather_provider = 'meteofor'`; перевірити `/help`, `/weather` / `/mailing` з аргументами, inline, екран провайдера в профілі, `checks/`.
- **Або чинити**: розбити `_get_weather_info_by_` (86 рядків) на частини, перевести на `forecast.py` + `render.py` як meteoprog; en — під питанням (Cloudflare).

## Відкриті питання

- Скільки користувачів з `meteofor` на проді: `SELECT weather_provider, count(*) FROM users GROUP BY 1`.
- Рішення розробника: видаляти чи чинити.
