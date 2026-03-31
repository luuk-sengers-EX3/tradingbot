"""add bots backtest bot_id preferred_currency

Revision ID: a1b2c3d4e5f6
Revises: 4b854c2a632f
Create Date: 2026-03-18 10:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "4b854c2a632f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create bots table
    op.create_table(
        "bots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("active_pair", sa.String(), nullable=False),
        sa.Column("strategy", sa.String(), nullable=False),
        sa.Column("max_position_size", sa.Float(), nullable=False),
        sa.Column("stop_loss_pct", sa.Float(), nullable=False),
        sa.Column("take_profit_pct", sa.Float(), nullable=False),
        sa.Column("max_daily_loss", sa.Float(), nullable=False),
        sa.Column("rsi_period", sa.Integer(), nullable=False),
        sa.Column("rsi_oversold", sa.Float(), nullable=False),
        sa.Column("rsi_overbought", sa.Float(), nullable=False),
        sa.Column("bb_period", sa.Integer(), nullable=False),
        sa.Column("bb_std", sa.Float(), nullable=False),
        sa.Column("volume_threshold", sa.Float(), nullable=False),
        sa.Column("initial_equity", sa.Float(), nullable=False),
        sa.Column("paper_trading", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # Create backtest_results table
    op.create_table(
        "backtest_results",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bot_id", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("ended_at", sa.DateTime(), nullable=False),
        sa.Column("pair", sa.String(), nullable=False),
        sa.Column("strategy", sa.String(), nullable=False),
        sa.Column("params", sa.Text(), nullable=False),
        sa.Column("total_trades", sa.Integer(), nullable=False),
        sa.Column("win_rate", sa.Float(), nullable=False),
        sa.Column("total_pnl", sa.Float(), nullable=False),
        sa.Column("max_drawdown", sa.Float(), nullable=False),
        sa.Column("sharpe_ratio", sa.Float(), nullable=False),
        sa.Column("equity_curve", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["bot_id"], ["bots.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    # Add bot_id to trades (nullable FK) — use batch for SQLite compatibility
    with op.batch_alter_table("trades") as batch_op:
        batch_op.add_column(sa.Column("bot_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key("fk_trades_bot_id", "bots", ["bot_id"], ["id"])

    # Add bot_id to decisions (nullable FK)
    with op.batch_alter_table("decisions") as batch_op:
        batch_op.add_column(sa.Column("bot_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key("fk_decisions_bot_id", "bots", ["bot_id"], ["id"])

    # Add preferred_currency to settings
    with op.batch_alter_table("settings") as batch_op:
        batch_op.add_column(
            sa.Column(
                "preferred_currency",
                sa.String(),
                server_default="USD",
                nullable=False,
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("settings") as batch_op:
        batch_op.drop_column("preferred_currency")

    with op.batch_alter_table("decisions") as batch_op:
        batch_op.drop_constraint("fk_decisions_bot_id", type_="foreignkey")
        batch_op.drop_column("bot_id")

    with op.batch_alter_table("trades") as batch_op:
        batch_op.drop_constraint("fk_trades_bot_id", type_="foreignkey")
        batch_op.drop_column("bot_id")

    op.drop_table("backtest_results")
    op.drop_table("bots")
