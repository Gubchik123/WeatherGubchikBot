import logging

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from data.config import BASE_DIR, SQLALCHEMY_DATABASE_URL


ALEMBIC_INI = BASE_DIR.parent / "alembic.ini"
# The first revision: the schema the bot had before Alembic (create_all)
INITIAL_REVISION = "0001"


def upgrade_db_to_head() -> None:
    """Applies all new migrations (on bot startup).
    A database created before Alembic is stamped with the initial revision
    first, so its existing tables aren't created again."""
    config = _get_alembic_config()
    if _is_created_before_alembic():
        logging.warning(
            "Database without alembic_version: "
            f"stamping it with the initial revision {INITIAL_REVISION}"
        )
        command.stamp(config, INITIAL_REVISION)
    command.upgrade(config, "head")


def _get_alembic_config() -> Config:
    """Returns the Alembic config of the bot."""
    config = Config(str(ALEMBIC_INI))
    config.attributes["from_bot"] = True  # * keep the bot's logging config
    return config


def _is_created_before_alembic() -> bool:
    """Checks if the bot tables exist, but Alembic has never run."""
    engine = create_engine(SQLALCHEMY_DATABASE_URL)  # * Alembic is sync
    try:
        tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()
    return "users" in tables and "alembic_version" not in tables
