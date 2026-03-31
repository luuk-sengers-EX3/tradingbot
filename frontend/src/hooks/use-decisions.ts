import { useCallback, useEffect, useRef, useState } from 'react';
import { apiGet } from '@/lib/api';
import { useWebSocket } from '@/hooks/use-websocket';
import { WsMessageType } from '@/types/ws';
import type { DecisionListResponse, DecisionFilters, DecisionResponse } from '@/types/decision';

interface UseDecisionsReturn {
  data: DecisionListResponse | null;
  isLoading: boolean;
  error: string | null;
  filters: DecisionFilters;
  setFilters: (filters: DecisionFilters) => void;
  refetch: () => Promise<void>;
  hasNewDecisions: boolean;
  dismissNewDecisions: () => void;
}

export function useDecisions(initialFilters?: DecisionFilters): UseDecisionsReturn {
  const [data, setData] = useState<DecisionListResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFiltersState] = useState<DecisionFilters>(initialFilters ?? { page: 1, per_page: 20 });
  const [hasNewDecisions, setHasNewDecisions] = useState(false);
  const filtersRef = useRef(filters);
  filtersRef.current = filters;
  const { subscribe } = useWebSocket();

  const fetchDecisions = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const result = await apiGet<DecisionListResponse>('/decisions', {
        ...filtersRef.current,
      } as Record<string, unknown>);
      setData(result);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to fetch decisions';
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchDecisions();
  }, [fetchDecisions, filters]);

  const setFilters = useCallback((newFilters: DecisionFilters) => {
    setFiltersState({ ...newFilters, page: newFilters.page ?? 1 });
    setHasNewDecisions(false);
  }, []);

  const dismissNewDecisions = useCallback(() => {
    setHasNewDecisions(false);
    void fetchDecisions();
  }, [fetchDecisions]);

  /* F-28: Live DECISION_NEW updates */
  useEffect(() => {
    return subscribe(WsMessageType.DECISION_NEW, (wsData) => {
      const current = filtersRef.current;
      const isUnfiltered = !current.strategy && !current.pair && !current.action;
      const isFirstPage = (current.page ?? 1) === 1;

      if (isUnfiltered && isFirstPage) {
        const newDecision = wsData as DecisionResponse;
        setData((prev) => {
          if (!prev) return prev;
          const items = [newDecision, ...prev.items.slice(0, prev.per_page - 1)];
          return { ...prev, items, total: prev.total + 1 };
        });
      } else {
        setHasNewDecisions(true);
      }
    });
  }, [subscribe]);

  return { data, isLoading, error, filters, setFilters, refetch: fetchDecisions, hasNewDecisions, dismissNewDecisions };
}
