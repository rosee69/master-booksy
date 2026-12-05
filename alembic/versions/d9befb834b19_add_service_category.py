"""add service category

Revision ID: d9befb834b19
Revises: 8e66415ed6aa
Create Date: 2026-12-05 01:58:34.208834
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d9befb834b19"
down_revision: str | Sequence[str] | None = "8e66415ed6aa"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "services",
        sa.Column("category", sa.String(length=30), nullable=True),
    )

    op.execute(
        """
        UPDATE services
        SET category = 'hair_atelier'
        WHERE name IN ('Haircut Demo', 'Premium Haircut')
        """
    )

    op.alter_column(
        "services",
        "category",
        existing_type=sa.String(length=30),
        nullable=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("services", "category")
