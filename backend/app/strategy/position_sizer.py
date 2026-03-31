"""Dynamic position sizing based on risk and ATR."""

from __future__ import annotations


def calculate_position_size(
    equity: float,
    risk_per_trade: float,
    entry_price: float,
    stop_distance: float,
    max_position_pct: float = 0.05,
) -> float:
    """Calculate position size based on risk per trade and stop distance.

    Uses the formula: quantity = (equity * risk_fraction) / stop_distance
    Capped at max_position_pct of equity.

    Args:
        equity: Current account equity.
        risk_per_trade: Fraction of equity to risk (e.g., 0.01 = 1%).
        entry_price: Expected entry price.
        stop_distance: Absolute price distance to stop loss.
        max_position_pct: Maximum position as fraction of equity.

    Returns:
        Position quantity (in base asset units).
    """
    if stop_distance <= 0 or entry_price <= 0 or equity <= 0:
        return 0.0

    risk_amount = equity * risk_per_trade
    quantity = risk_amount / stop_distance

    # Cap at max position
    max_quantity = (equity * max_position_pct) / entry_price
    return min(quantity, max_quantity)
