import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMINS = [
    int(admin_chat_id) for admin_chat_id in str(os.getenv("ADMINS")).split(",")
]
# Sync URL (Alembic, psycopg2); the bot itself uses asyncpg
SQLALCHEMY_DATABASE_URL = str(os.getenv("DATABASE_URL")).replace(
    "postgres://", "postgresql://", 1
)
ASYNC_DATABASE_URL = (
    make_url(SQLALCHEMY_DATABASE_URL)
    .set(drivername="postgresql+asyncpg")
    .render_as_string(hide_password=False)
    if "://" in SQLALCHEMY_DATABASE_URL
    else SQLALCHEMY_DATABASE_URL
)

BASE_DIR = Path(__file__).parent.parent

LOCALES_DIR = BASE_DIR / "locales"
I18N_DOMAIN = os.getenv("I18N_DOMAIN", "messages")

DEFAULT_LOCALE = os.getenv("LOCALE", "en")
DEFAULT_TIMEZONE = os.getenv("TIMEZONE", "UTC")

# * Provider = a package right in utils/weather/ (not its subpackages)
WEATHER_PROVIDERS = sorted(
    path.name
    for path in (BASE_DIR / "utils" / "weather").iterdir()
    if path.is_dir() and not path.name.startswith("__")
)

LANGUAGES = ["en"] + [
    os.path.basename(dir[0])
    for dir in os.walk(LOCALES_DIR)
    if len(os.path.basename(dir[0])) == 2
]

MAILING_TIMES = [6, 9, 12, 15, 18, 21]

# Seconds to wait for a weather provider site before giving up
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT") or 15)

# "1" — the bot works on the Telegram test server (a test account and a bot
# from the test @BotFather): widgets are allowed there for every bot
TELEGRAM_TEST_SERVER = os.getenv("TELEGRAM_TEST_SERVER") == "1"
