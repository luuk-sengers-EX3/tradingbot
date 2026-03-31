import { useCallback, useEffect, useState } from 'react';
import { apiGet, apiPost } from '@/lib/api';
import { useWebSocket } from '@/hooks/use-websocket';
import { WsMessageType } from '@/types/ws';
import type { BotStatus } from '@/types/bot';
import type { BotStatusPayload } from '@/types/ws';

interface UseBotStatusReturn {
  botStatus: BotStatus | null;
  isLoading: boolean;
  error: string | null;
  refetch: () => Promise<void>;
  startBot: () => Promise<void>;
  stopBot: () => Promise<void>;
  emergencyStopBot: () => Promise<void>;
}

export function useBotStatus(): UseBotStatusReturn {
  const [botStatus, setBotStatus] = useState<BotStatus | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { subscribe } = useWebSocket();

  const fetchStatus = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await apiGet<BotStatus>('/bot/status');
      setBotStatus(data);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to fetch bot status';
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchStatus();
  }, [fetchStatus]);

  useEffect(() => {
    return subscribe(WsMessageType.BOT_STATUS, (data) => {
      const payload = data as BotStatusPayload;
      setBotStatus(payload);
    });
  }, [subscribe]);

  const startBot = useCallback(async () => {
    try {
      setError(null);
      await apiPost('/bot/start');
      await fetchStatus();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to start bot';
      setError(message);
      throw err;
    }
  }, [fetchStatus]);

  const stopBot = useCallback(async () => {
    try {
      setError(null);
      await apiPost('/bot/stop');
      await fetchStatus();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to stop bot';
      setError(message);
      throw err;
    }
  }, [fetchStatus]);

  const emergencyStopBot = useCallback(async () => {
    try {
      setError(null);
      await apiPost('/bot/emergency-stop');
      await fetchStatus();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to emergency stop bot';
      setError(message);
      throw err;
    }
  }, [fetchStatus]);

  return { botStatus, isLoading, error, refetch: fetchStatus, startBot, stopBot, emergencyStopBot };
}
