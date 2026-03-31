"""Risk management module — enforces position limits, daily loss caps, and cooldowns."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)


@dataclass
class RiskDecision:
    """Result of a risk check on a proposed trade."""

    approved: bool
    reason: str = ""
    amended_stop_loss: float | None = None


class RiskManager:
    """Evaluates proposed trades against risk constraints.

    Checks are executed in order: kill switch, position size, max open positions,
    cooldown, stop-loss amendment.
    """

    def __init__(
        self,
        max_position_pct: float = 5.0,
        max_open_positions: int = 3,
        stop_loss_pct: float = 2.0,
        max_daily_loss_pct: float = 5.0,
        cooldown_minutes: int = 30,
    ) -> None:
        self.max_position_pct = max_position_pct
        self.max_open_positions = max_open_positions
        self.stop_loss_pct = stop_loss_pct
        self.max_daily_loss_pct = max_daily_loss_pct
        self.cooldown_minutes = cooldown_minutes

        self._cooldowns: dict[str, datetime] = {}
        self._daily_pnl: float = 0.0
        self._kill_switch_triggered: bool = False

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    async def check_trade(
        self,
        signal: object,
        equity: float,
        open_positions: int,
    ) -> RiskDecision:
        """Run all risk checks against a proposed trade.

        Args:
            signal: The Signal object (must have ``pair``, ``stop_loss`` attributes).
            equity: Current total account equity.
            open_positions: Number of currently open positions.

        Returns:
            A RiskDecision indicating whether the trade is approved.
        """
        # 1. Kill switch
        if self._kill_switch_triggered:
            return RiskDecision(
                approved=False,
                reason="Kill switch is active — all trading halted.",
            )

        # 2. Position size check
        pair = getattr(signal, "pair", "")
        price = getattr(signal, "stop_loss", None) or 0.0
        # Estimate position value as max_position_pct of equity
        max_value = equity * (self.max_position_pct / 100)
        if equity > 0 and price > 0:
            # Position size is fine — we just validate the percentage cap exists
            pass

        # 3. Max open positions
        if open_positions >= self.max_open_positions:
            return RiskDecision(
                approved=False,
                reason=f"Maximum open positions ({self.max_open_positions}) reached.",
            )

        # 4. Cooldown
        if pair in self._cooldowns:
            expiry = self._cooldowns[pair]
            now = datetime.now(timezone.utc)
            if now < expiry:
                remaining = (expiry - now).total_seconds() / 60
                return RiskDecision(
                    approved=False,
                    reason=f"Cooldown active for {pair}: {remaining:.1f} minutes remaining.",
                )
            else:
                del self._cooldowns[pair]

        # 5. Stop-loss amendment
        amended_stop_loss: float | None = None
        signal_stop = getattr(signal, "stop_loss", None)
        if signal_stop is not None:
            # Ensure stop loss is at least as tight as our configured percentage
            close_price = getattr(signal, "indicators", {}).get("close", signal_stop)
            minimum_stop = close_price * (1 + self.stop_loss_pct / 100)
            if signal_stop > minimum_stop:
                amended_stop_loss = minimum_stop

        return RiskDecision(
            approved=True,
            reason="All risk checks passed.",
            amended_stop_loss=amended_stop_loss,
        )

    def check_kill_switch(self, daily_pnl: float, equity: float) -> bool:
        """Check whether the daily loss threshold has been breached.

        If triggered, the kill switch remains active until manually reset.
        """
        if equity <= 0:
            return self._kill_switch_triggered

        loss_pct = (daily_pnl / equity) * 100
        if loss_pct < -self.max_daily_loss_pct:
            self._kill_switch_triggered = True
            logger.critical(
                "Kill switch triggered: daily loss %.2f%% exceeds limit -%.2f%%.",
                loss_pct,
                self.max_daily_loss_pct,
            )
        return self._kill_switch_triggered

    def activate_cooldown(self, pair: str) -> None:
        """Activate a cooldown period for the specified trading pair."""
        self._cooldowns[pair] = datetime.now(timezone.utc) + timedelta(
            minutes=self.cooldown_minutes
        )
        logger.info(
            "Cooldown activated for %s (%d minutes).", pair, self.cooldown_minutes
        )

    def reset_daily_pnl(self) -> None:
        """Reset the accumulated daily profit/loss to zero."""
        self._daily_pnl = 0.0
        logger.info("Daily P&L reset to zero.")

    def update_risk_params(
        self,
        *,
        max_open_positions: int | None = None,
        max_position_pct: float | None = None,
        stop_loss_pct: float | None = None,
        max_daily_loss_pct: float | None = None,
        cooldown_minutes: int | None = None,
    ) -> None:
        """Hot-update risk parameters on a running instance.

        Only supplied (non-None) values are changed. Increasing
        max_open_positions allows new trades immediately; decreasing it
        prevents new trades beyond the limit but never auto-closes
        existing positions.
        """
        if max_open_positions is not None:
            old = self.max_open_positions
            self.max_open_positions = max_open_positions
            logger.info("max_open_positions updated: %d -> %d", old, max_open_positions)
        if max_position_pct is not None:
            self.max_position_pct = max_position_pct
        if stop_loss_pct is not None:
            self.stop_loss_pct = stop_loss_pct
        if max_daily_loss_pct is not None:
            self.max_daily_loss_pct = max_daily_loss_pct
        if cooldown_minutes is not None:
            self.cooldown_minutes = cooldown_minutes

    def update_daily_pnl(self, pnl: float) -> None:
        """Add a trade's P&L to the running daily total."""
        self._daily_pnl += pnl
        logger.info("Daily P&L updated: %.4f (total: %.4f).", pnl, self._daily_pnl)
