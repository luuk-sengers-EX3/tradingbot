"""PaperExecutor — simulates realistic trade fills for paper trading with fees and slippage."""

from __future__ import annotations

import logging
import random
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class PaperFill:
    """Result of a simulated paper trade fill."""

    fill_price: float       # Price after slippage
    fee: float              # Fee amount in quote currency
    net_cost: float         # Total cost including fee (for opening)
    slippage_amount: float  # How much price moved due to slippage


class PaperExecutor:
    """Simulates realistic order fills for paper trading.

    Applies configurable slippage and exchange fees to produce
    fill prices that better approximate real trading conditions.
    """

    def __init__(
        self,
        fee_rate: float = 0.0026,      # Kraken taker fee: 0.26%
        slippage_rate: float = 0.0005,  # 0.05% avg slippage
        slippage_std: float = 0.0003,   # Randomness in slippage
    ) -> None:
        self.fee_rate = fee_rate
        self.slippage_rate = slippage_rate
        self.slippage_std = slippage_std

    def simulate_fill(
        self,
        raw_price: float,
        quantity: float,
        direction: str,  # "sell" for opening short, "buy" for closing short
    ) -> PaperFill:
        """Simulate a market order fill with slippage and fees.

        For a short sell:
          - Slippage pushes price DOWN (worse fill for seller)
          - Fee is charged on the notional value

        For a buy to close:
          - Slippage pushes price UP (worse fill for buyer)
          - Fee is charged on the notional value

        Args:
            raw_price: The current market price (last close).
            quantity: The order quantity.
            direction: "sell" for opening a short, "buy" for closing a short.

        Returns:
            A PaperFill with the simulated execution details.
        """
        # Generate random slippage around the configured rate
        slippage_pct = max(0.0, random.gauss(self.slippage_rate, self.slippage_std))

        if direction == "sell":
            # Selling: slippage works against us (price slips down)
            slippage_amount = raw_price * slippage_pct
            fill_price = raw_price - slippage_amount
        else:
            # Buying: slippage works against us (price slips up)
            slippage_amount = raw_price * slippage_pct
            fill_price = raw_price + slippage_amount

        # Calculate fee on notional value
        notional = fill_price * quantity
        fee = notional * self.fee_rate

        # Net cost: for sell, we receive (notional - fee); for buy, we pay (notional + fee)
        if direction == "sell":
            net_cost = notional - fee
        else:
            net_cost = notional + fee

        logger.debug(
            "Paper fill: direction=%s raw=%.4f fill=%.4f slip=%.4f fee=%.4f net=%.4f",
            direction,
            raw_price,
            fill_price,
            slippage_amount,
            fee,
            net_cost,
        )

        return PaperFill(
            fill_price=fill_price,
            fee=fee,
            net_cost=net_cost,
            slippage_amount=slippage_amount,
        )

    def calculate_short_pnl(
        self,
        entry_fill: PaperFill,
        exit_fill: PaperFill,
        quantity: float,
    ) -> float:
        """Calculate realized P&L for a short position including all costs.

        Short P&L = (entry_price - exit_price) * quantity - entry_fee - exit_fee

        Args:
            entry_fill: The fill from opening the short (sell).
            exit_fill: The fill from closing the short (buy).
            quantity: Position size.

        Returns:
            Net realized P&L after fees and slippage.
        """
        gross_pnl = (entry_fill.fill_price - exit_fill.fill_price) * quantity
        net_pnl = gross_pnl - entry_fill.fee - exit_fill.fee
        return net_pnl
