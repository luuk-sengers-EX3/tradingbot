import { useCallback, useEffect, useRef, useState } from 'react';
import { apiGet } from '@/lib/api';
import type { TradeListResponse, TradeFilters } from '@/types/trade';

interface UseTradesReturn {
  data: TradeListResponse | null;
  isLoading: boolean;
  error: string | null;
  refetch: () => Promise<void>;
}

export function useTrades(
  params?: TradeFilters,
  options?: { refetchInterval?: number },
): UseTradesReturn {
  const [data, setData] = useState<TradeListResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const paramsRef = useRef(params);
  paramsRef.current = params;

  const fetchTrades = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const result = await apiGet<TradeListResponse>('/trades', {
        ...paramsRef.current,
      } as Record<string, unknown>);
      setData(result);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to fetch trades';
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchTrades();
  }, [fetchTrades]);

  useEffect(() => {
    if (!options?.refetchInterval) return;
    const interval = setInterval(() => void fetchTrades(), options.refetchInterval);
    return () => clearInterval(interval);
  }, [fetchTrades, options?.refetchInterval]);

  return { data, isLoading, error, refetch: fetchTrades };
}
