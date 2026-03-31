"""add strategy parameter columns to test_runs

Revision ID: c3d4e5f6g7h8
Revises: b2c3d4e5f6g7
Create Date: 2026-03-24 14:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c3d4e5f6g7h8"
down_revision: Union[str, None] = "b2c3d4e5f6g7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("test_runs") as batch_op:
        batch_op.add_column(
            sa.Column("strategy_override", sa.String(), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                "use_atr_stops",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("1"),
            )
        )
        batch_op.add_column(
            sa.Column(
                "atr_multiplier",
                sa.Float(),
                nullable=False,
                server_default=sa.text("2.0"),
            )
        )
        batch_op.add_column(
            sa.Column(
                "use_trend_filter",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("1"),
            )
        )
        batch_op.add_column(
            sa.Column(
                "use_regime_detection",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("0"),
            )
        )
        batch_op.add_column(
            sa.Column(
                "allow_longs",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("0"),
            )
        )
        batch_op.add_column(
            sa.Column(
                "risk_per_trade",
                sa.Float(),
                nullable=False,
                server_default=sa.text("0.01"),
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("test_runs") as batch_op:
        batch_op.drop_column("risk_per_trade")
        batch_op.drop_column("allow_longs")
        batch_op.drop_column("use_regime_detection")
        batch_op.drop_column("use_trend_filter")
        batch_op.drop_column("atr_multiplier")
        batch_op.drop_column("use_atr_stops")
        batch_op.drop_column("strategy_override")
