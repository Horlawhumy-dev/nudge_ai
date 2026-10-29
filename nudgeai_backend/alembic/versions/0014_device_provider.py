"""devices know which push service their token belongs to

Revision ID: 0014_device_provider
Revises: 0013_task_reminders

``devices.provider`` is ``expo`` (an Expo push token) or ``fcm`` (a Firebase Cloud Messaging
registration token). FCM tokens can be long, so the token column is widened too.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0014_device_provider"
down_revision: str | None = "0013_task_reminders"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "devices",
        sa.Column("provider", sa.String(length=8), server_default="expo", nullable=False),
    )
    op.create_check_constraint("ck_device_provider", "devices", "provider in ('expo','fcm')")
    op.alter_column("devices", "token", type_=sa.String(length=512), existing_nullable=False)


def downgrade() -> None:
    op.execute("DELETE FROM devices WHERE provider = 'fcm' OR length(token) > 255")
    op.alter_column("devices", "token", type_=sa.String(length=255), existing_nullable=False)
    op.drop_constraint("ck_device_provider", "devices", type_="check")
    op.drop_column("devices", "provider")
