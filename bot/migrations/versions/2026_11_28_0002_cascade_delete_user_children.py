"""cascade delete user children

Deleting a user (e.g. who blocked the bot) failed on the foreign keys
of their search logs and mailing: they had no ON DELETE CASCADE.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-28 17:30:00

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (table, column, constraint name given by PostgreSQL to create_all's FKs)
USER_FOREIGN_KEYS = (
    ("search_logs", "user_id", "search_logs_user_id_fkey"),
    ("mailing", "id_user_id", "mailing_id_user_id_fkey"),
)


def upgrade() -> None:
    _recreate_user_foreign_keys(ondelete="CASCADE")


def downgrade() -> None:
    _recreate_user_foreign_keys(ondelete=None)


def _recreate_user_foreign_keys(ondelete: Union[str, None]) -> None:
    """Recreates the foreign keys to users with the given ON DELETE."""
    for table, column, name in USER_FOREIGN_KEYS:
        # * IF EXISTS: the old database was made by create_all, not Alembic
        op.execute(f'ALTER TABLE {table} DROP CONSTRAINT IF EXISTS "{name}"')
        op.create_foreign_key(
            name, table, "users", [column], ["chat_id"], ondelete=ondelete
        )
