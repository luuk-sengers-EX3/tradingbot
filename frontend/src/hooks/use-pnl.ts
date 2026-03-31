import { useEffect, useState } from 'react';
import { useWebSocket } from '@/hooks/use-websocket';
import { WsMessageType } from '@/types/ws';
import type { PnlTickPayload } from '@/types/ws';

export interface PnlData {
  realised: number;
  unrealised: number;
}

interface UsePnlReturn {
  pnl: PnlData | null;
  isLoading: boolean;
  error: string | null;
}

export function usePnl(): UsePnlReturn {
  const [pnl, setPnl] = useState<PnlData | null>(null);
  const [isLoading] = useState(false);
  const [error] = useState<string | null>(null);
  const { subscribe } = useWebSocket();

  useEffect(() => {
    return subscribe(WsMessageType.PNL_TICK, (data) => {
      const payload = data as PnlTickPayload;
      setPnl({ realised: payload.realised, unrealised: payload.unrealised });
    });
  }, [subscribe]);

  return { pnl, isLoading, error };
}
