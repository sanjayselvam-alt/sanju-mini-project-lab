"""Add CRM audit events and archive timestamps.

Revision ID: 0002_audit_archive
Revises: 0001_initial
"""
from alembic import op

revision = "0002_audit_archive"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The frozen initial migration may already contain these nullable fields
    # on a fresh install. IF NOT EXISTS also upgrades databases stamped at
    # the earlier 0001 revision without destructive changes.
    for table_name in ("companies", "contacts", "deals", "tasks"):
        op.execute(f'ALTER TABLE "{table_name}" ADD COLUMN IF NOT EXISTS archived_at TIMESTAMPTZ NULL')

    op.execute("""
        CREATE TABLE IF NOT EXISTS audit_events (
            id UUID PRIMARY KEY,
            organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
            actor_user_id UUID NULL REFERENCES users(id) ON DELETE SET NULL,
            action VARCHAR(40) NOT NULL,
            entity_type VARCHAR(40) NOT NULL,
            entity_id VARCHAR(36) NOT NULL,
            details JSON NOT NULL DEFAULT '{}'::json,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_audit_events_organization_id ON audit_events (organization_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_audit_org_created ON audit_events (organization_id, created_at)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS audit_events")
    for table_name in ("tasks", "deals", "contacts", "companies"):
        op.execute(f'ALTER TABLE "{table_name}" DROP COLUMN IF EXISTS archived_at')
