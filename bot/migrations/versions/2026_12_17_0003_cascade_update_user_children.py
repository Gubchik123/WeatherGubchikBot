"""cascade update user children

A group upgraded to a supergroup gets a new chat id: the user's chat_id
(primary key) is changed, and their search logs and mailing must follow.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-17 12:00:00

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (table, column, constraint name)
USER_FOREIGN_KEYS = (
    ("search_logs", "user_id", "search_logs_user_id_fkey"),
    ("mailing", "id_user_id", "mailing_id_user_id_fkey"),
)


def upgrade() -> None:
    _recreate_user_foreign_keys(onupdate="CASCADE")


def downgrade() -> None:
    _recreate_user_foreign_keys(onupdate=None)


def _recreate_user_foreign_keys(onupdate: Union[str, None]) -> None:
    """Recreates the foreign keys to users with the given ON UPDATE
    (ON DELETE CASCADE is kept)."""
    for table, column, name in USER_FOREIGN_KEYS:
        op.drop_constraint(name, table, type_="foreignkey")
        op.create_foreign_key(
            name,
            table,
            "users",
            [column],
            ["chat_id"],
            ondelete="CASCADE",
            onupdate=onupdate,
        )
