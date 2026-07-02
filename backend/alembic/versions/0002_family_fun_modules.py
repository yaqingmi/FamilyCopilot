"""add family fun modules: rewards, business game, outing ideas

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-13

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "reward_members",
        sa.Column("id", sa.String(length=40), primary_key=True),
        sa.Column("user_id", sa.String(length=40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("emoji", sa.String(length=16), nullable=False, server_default="🐵"),
        sa.Column("badge", sa.String(length=16), nullable=False, server_default="⭐"),
        sa.Column("flowers", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_reward_members_user_id", "reward_members", ["user_id"])

    op.create_table(
        "business_games",
        sa.Column("user_id", sa.String(length=40), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("money", sa.Float(), nullable=False, server_default="100"),
        sa.Column("total_earned", sa.Float(), nullable=False, server_default="100"),
        sa.Column("shops", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("last_tick", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "outing_ideas",
        sa.Column("id", sa.String(length=40), primary_key=True),
        sa.Column("user_id", sa.String(length=40), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("icon", sa.String(length=16), nullable=False, server_default="🎉"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_outing_ideas_user_id", "outing_ideas", ["user_id"])


def downgrade() -> None:
    op.drop_table("outing_ideas")
    op.drop_table("business_games")
    op.drop_table("reward_members")
