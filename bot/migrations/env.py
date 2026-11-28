from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from data.config import SQLALCHEMY_DATABASE_URL
from utils.db.db import Base
from utils.db import models  # noqa: F401 (registers the models in Base)


config = context.config

# * The bot configures logging itself (utils/logging.py)
if config.config_file_name is not None and not config.attributes.get(
    "from_bot"
):
    fileConfig(config.config_file_name)

config.set_main_option(
    "sqlalchemy.url", SQLALCHEMY_DATABASE_URL.replace("%", "%%")
)
target_metadata = Base.metadata

# Tables that live in the same database but aren't the bot's models
IGNORED_TABLES = {
    "apscheduler_jobs",  # Old per-user mailing jobs (before 28.11.2026)
}


def include_object(object_, name, type_, reflected, compare_to) -> bool:
    """Hides the ignored tables from autogenerate."""
    return not (type_ == "table" and name in IGNORED_TABLES)


def run_migrations_offline() -> None:
    """Runs migrations in 'offline' mode (prints SQL)."""
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Runs migrations on the database."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
