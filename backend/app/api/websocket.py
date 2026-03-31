"""Dashboard WebSocket manager for real-time updates to connected clients."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

# Message type constants
POSITION_UPDATE = "position_update"
PNL_TICK = "pnl_tick"
KILL_SWITCH = "kill_switch"
BOT_STATUS = "bot_status"
DECISION_NEW = "decision_new"
ERROR = "error"

router = APIRouter()


class ConnectionManager:
    """Manages active WebSocket connections for the dashboard."""

    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        self._connections.add(websocket)
        logger.info("WebSocket client connected. Total: %d", len(self._connections))

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove a WebSocket connection from the active set."""
        self._connections.discard(websocket)
        logger.info("WebSocket client disconnected. Total: %d", len(self._connections))

    async def broadcast(self, message: dict[str, Any]) -> None:
        """Send a message to all connected clients, removing dead connections."""
        dead: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._connections.discard(ws)

    async def send_personal(
        self, websocket: WebSocket, message: dict[str, Any]
    ) -> None:
        """Send a message to a single connected client."""
        try:
            await websocket.send_json(message)
        except Exception:
            self._connections.discard(websocket)


# Module-level singleton — imported by the trading engine for broadcasting
manager = ConnectionManager()


@router.websocket("/ws/dashboard")
async def dashboard_websocket(websocket: WebSocket) -> None:
    """WebSocket endpoint for the dashboard — sends bot status on connect, then keeps alive."""
    await manager.connect(websocket)
    try:
        # Send current bot status on connect
        engine = websocket.app.state.trading_engine
        status_msg = {
            "type": BOT_STATUS,
            "data": {
                "active": engine._running,
                "paper_trading": True,
                "open_positions": 0,
            },
        }
        await manager.send_personal(websocket, status_msg)

        # Keep-alive receive loop
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)
