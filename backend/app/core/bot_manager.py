"""BotManager — manages multiple TradingEngine instances, one per bot."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.trading_engine import TradingEngine
from app.models.bot import Bot

logger = logging.getLogger(__name__)


class BotManager:
    """Lifecycle manager for multiple named TradingEngine instances."""

    def __init__(self) -> None:
        self._bots: dict[int, TradingEngine] = {}  # bot_id -> TradingEngine
        self._db_factory: async_sessionmaker | None = None

    def set_db_factory(self, factory: async_sessionmaker) -> None:
        """Attach the async session factory used to load bot configs."""
        self._db_factory = factory

    async def start_bot(
        self, bot_id: int, test_run_id: int | None = None
    ) -> None:
        """Start a bot by its DB id.

        If *test_run_id* is provided, the engine runs in paper-trading
        test mode with a PaperExecutor and VirtualPortfolio attached.
        """
        if bot_id in self._bots and self._bots[bot_id]._running:
            raise ValueError(f"Bot {bot_id} is already running.")
        if self._db_factory is None:
            raise RuntimeError("BotManager not initialized with db_factory.")

        async with self._db_factory() as db:
            result = await db.execute(select(Bot).where(Bot.id == bot_id))
            bot = result.scalar_one_or_none()
            if bot is None:
                raise ValueError(f"Bot {bot_id} not found.")

            engine = TradingEngine(bot_config=bot)
            engine._test_run_id = test_run_id
            self._bots[bot_id] = engine
            await engine.start(self._db_factory)

            bot.is_active = True
            await db.commit()
            logger.info("Bot %d (%s) started. test_run=%s", bot_id, bot.name, test_run_id)

    async def stop_bot(self, bot_id: int) -> None:
        """Stop a running bot.

        If the engine exists but has already stopped (e.g. the trading
        loop crashed), we still clean up the DB flag and remove the
        engine from the registry so the UI stays in sync.
        """
        engine = self._bots.get(bot_id)

        if engine is not None and engine._running:
            await engine.stop()

        # Always clean up registry and DB state.  Handles the case where
        # the server restarted (engine is None) but is_active is still
        # True in the DB, or where the loop crashed and _running is False.
        self._bots.pop(bot_id, None)
        if self._db_factory:
            async with self._db_factory() as db:
                result = await db.execute(select(Bot).where(Bot.id == bot_id))
                bot = result.scalar_one_or_none()
                if bot is None:
                    raise ValueError(f"Bot {bot_id} not found.")
                bot.is_active = False
                await db.commit()
        logger.info("Bot %d stopped.", bot_id)

    async def emergency_stop_all(self, db: AsyncSession) -> int:
        """Emergency stop all running bots. Returns total positions closed."""
        count = 0
        for bot_id, engine in list(self._bots.items()):
            if engine._running:
                try:
                    n = await engine.emergency_stop(db)
                    count += n
                except Exception as exc:
                    logger.error("Emergency stop failed for bot %d: %s", bot_id, exc)
        return count

    def get_engine(self, bot_id: int) -> TradingEngine | None:
        """Return the TradingEngine for a given bot_id, or None if not loaded."""
        return self._bots.get(bot_id)

    def list_running(self) -> list[int]:
        """Return the list of bot_ids whose engines are currently running."""
        return [bid for bid, eng in self._bots.items() if eng._running]
