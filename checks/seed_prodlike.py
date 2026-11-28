"""Makes a database like the old prod one: schema of create_all (revision
0001, then without alembic_version), FKs without CASCADE, a few users:

user 1 ua Europe/Kyiv, mailing 9:00 today Kyiv, search logs;
user 2 en Asia/Kolkata (hourly, provider meteofor), muted mailing 6:00 week London;
group -100 ru UTC, mailing 21:00 today Kyiv.

DATABASE_URL must point to an empty test database.
"""
import os
import pathlib
import subprocess
import sys

from sqlalchemy import create_engine, text

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent

url = os.environ["DATABASE_URL"]
assert "test" in url or "check" in url, "Not a test database: " + url

subprocess.run(
    [sys.executable, "-m", "alembic", "upgrade", "0001"],
    cwd=ROOT,
    check=True,
    capture_output=True,
)
engine = create_engine(url)
with engine.begin() as c:
    c.execute(text("DROP TABLE alembic_version"))  # * as before Alembic
    c.execute(text(
        "INSERT INTO users(chat_id, username, full_name, locale, timezone, "
        "weather_provider, hourly, created) VALUES "
        "(1, 'a', 'A', 'ua', 'Europe/Kyiv', 'meteoprog', false, now()),"
        "(2, 'b', 'B', 'en', 'Asia/Kolkata', 'meteofor', true, now()),"
        "(-100, null, 'Chan', 'ru', 'UTC', 'meteoprog', false, now())"
    ))
    c.execute(text(
        "INSERT INTO weather_provider_info(city, time, type) VALUES "
        "('Kyiv', '', 'weather'), ('London', '6_10', 'weather')"
    ))
    c.execute(text(
        "INSERT INTO mailing(id_user_id, mute, city, time_int, time_title, "
        "weather_provider_info_id) VALUES "
        "(1, false, 'Київ', 9, 'сьогодні', 1),"
        "(2, true, 'London', 6, 'week', 2),"
        "(-100, false, 'Kyiv', 21, 'today', 1)"
    ))
    c.execute(text(
        "INSERT INTO search_logs(city, locale, count, user_id) VALUES "
        "('Київ', 'ua', 3, 1), ('London', 'en', 1, 2)"
    ))
engine.dispose()
print("prod-like database is ready")
