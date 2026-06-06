"""add owner_id to events

Revision ID: 004
Revises: 003
Create Date: 2026-05-29

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(sa.text("DELETE FROM events"))

    op.add_column(
        "events",
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=False),
    )
    op.create_foreign_key(
        "fk_events_owner_id_users",
        "events",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_events_owner_id", "events", ["owner_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_events_owner_id", table_name="events")
    op.drop_constraint("fk_events_owner_id_users", "events", type_="foreignkey")
    op.drop_column("events", "owner_id")
