import { useEffect, useState } from 'react';
import { useWebSocket } from '@/hooks/use-websocket';
import { WsMessageType } from '@/types/ws';
import type { PositionUpdatePayload } from '@/types/ws';

export interface Position {
  pair: string;
  strategy: string;
  entry_price: number;
  current_price: number;
  unrealised_pnl: number;
  quantity: number;
  opened_at: string;
  paper?: boolean;
  direction?: string;
  tradeId?: number;
  leverage?: number;
  market_type?: string;
  liq_price?: number;
  margin?: number;
  stop_loss_price?: number;
  take_profit_price?: number;
}

interface UsePositionsReturn {
  positions: Position[];
  isLoading: boolean;
  error: string | null;
}

export function usePositions(): UsePositionsReturn {
  const [positions, setPositions] = useState<Position[]>([]);
  const [isLoading] = useState(false);
  const [error] = useState<string | null>(null);
  const { subscribe } = useWebSocket();

  useEffect(() => {
    return subscribe(WsMessageType.POSITION_UPDATE, (data) => {
      const payload = data as PositionUpdatePayload;
      setPositions(payload.positions.map((p: Record<string, unknown>) => ({
        pair: String(p.pair ?? ''),
        strategy: String(p.strategy ?? ''),
        entry_price: Number(p.entry_price ?? 0),
        current_price: Number(p.current_price ?? 0),
        unrealised_pnl: Number(p.unrealised_pnl ?? 0),
        quantity: Number(p.quantity ?? 0),
        opened_at: String(p.opened_at ?? ''),
        paper: Boolean(p.paper),
        direction: String(p.direction ?? 'short'),
        tradeId: p.tradeId != null ? Number(p.tradeId) : undefined,
        leverage: p.leverage != null ? Number(p.leverage) : undefined,
        market_type: p.market_type != null ? String(p.market_type) : undefined,
        liq_price: p.liq_price != null ? Number(p.liq_price) : undefined,
        margin: p.margin != null ? Number(p.margin) : undefined,
        stop_loss_price: p.stop_loss_price != null ? Number(p.stop_loss_price) : undefined,
        take_profit_price: p.take_profit_price != null ? Number(p.take_profit_price) : undefined,
      })));
    });
  }, [subscribe]);

  return { positions, isLoading, error };
}
