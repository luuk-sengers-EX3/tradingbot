"""Add trend following params and candle_interval to bots.

Revision ID: d4e5f6g7h8i9
Revises: c3d4e5f6g7h8
Create Date: 2026-03-24
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6g7h8i9"
down_revision: str = "c3d4e5f6g7h8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("bots") as batch_op:
        batch_op.add_column(sa.Column("fast_ema", sa.Integer(), server_default="20", nullable=False))
        batch_op.add_column(sa.Column("slow_ema", sa.Integer(), server_default="50", nullable=False))
        batch_op.add_column(sa.Column("adx_threshold", sa.Float(), server_default="25.0", nullable=False))
        batch_op.add_column(sa.Column("candle_interval", sa.Integer(), server_default="5", nullable=False))


def downgrade() -> None:
    with op.batch_alter_table("bots") as batch_op:
        batch_op.drop_column("candle_interval")
        batch_op.drop_column("adx_threshold")
        batch_op.drop_column("slow_ema")
        batch_op.drop_column("fast_ema")
