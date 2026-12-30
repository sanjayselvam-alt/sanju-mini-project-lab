"""Initial LeadFlow CRM schema (stable baseline).

Revision ID: 0001_initial
"""
from alembic import op

from app.db import Base
from app import models  # noqa: F401 - register ORM metadata

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

_BASELINE_TABLES = [
    "organizations",
    "users",
    "memberships",
    "companies",
    "contacts",
    "deals",
    "activities",
    "tasks",
    "oauth_states",
    "gmail_connections",
]


def upgrade() -> None:
    metadata = Base.metadata
    Base.metadata.create_all(
        bind=op.get_bind(),
        tables=[metadata.tables[name] for name in _BASELINE_TABLES],
    )


def downgrade() -> None:
    metadata = Base.metadata
    Base.metadata.drop_all(
        bind=op.get_bind(),
        tables=[metadata.tables[name] for name in reversed(_BASELINE_TABLES)],
    )
