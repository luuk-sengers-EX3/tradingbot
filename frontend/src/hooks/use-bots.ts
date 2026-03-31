import { useCallback, useState } from 'react';
import { apiGet, apiPost, apiPut, apiDelete } from '@/lib/api';
import type { Bot, CreateBotRequest, UpdateBotRequest, BacktestResult, TestRun, StartTestRunRequest } from '@/types/bot';

export function useBots() {
  const [bots, setBots] = useState<Bot[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchBots = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await apiGet<Bot[]>('/bots');
      setBots(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch bots');
    } finally {
      setIsLoading(false);
    }
  }, []);

  const createBot = useCallback(
    async (payload: CreateBotRequest): Promise<Bot> => {
      const data = await apiPost<Bot>('/bots', payload);
      await fetchBots();
      return data;
    },
    [fetchBots],
  );

  const updateBot = useCallback(
    async (id: number, payload: UpdateBotRequest): Promise<Bot> => {
      const data = await apiPut<Bot>(`/bots/${id}`, payload);
      await fetchBots();
      return data;
    },
    [fetchBots],
  );

  const deleteBot = useCallback(
    async (id: number): Promise<void> => {
      await apiDelete(`/bots/${id}`);
      await fetchBots();
    },
    [fetchBots],
  );

  const startBot = useCallback(
    async (id: number): Promise<void> => {
      await apiPost(`/bots/${id}/start`);
      await fetchBots();
    },
    [fetchBots],
  );

  const stopBot = useCallback(
    async (id: number): Promise<void> => {
      await apiPost(`/bots/${id}/stop`);
      await fetchBots();
    },
    [fetchBots],
  );

  const runBacktest = useCallback(
    async (
      id: number,
      startDate: string,
      endDate: string,
      interval: number = 60,
      feeRate: number = 0.0026,
      slippageRate: number = 0.0005,
      extraParams: Record<string, number> = {},
    ): Promise<BacktestResult> => {
      return await apiPost<BacktestResult>(`/bots/${id}/backtest`, {
        start_date: startDate,
        end_date: endDate,
        interval,
        fee_rate: feeRate,
        slippage_rate: slippageRate,
        ...extraParams,
      });
    },
    [],
  );

  const fetchBacktests = useCallback(async (id: number): Promise<BacktestResult[]> => {
    return await apiGet<BacktestResult[]>(`/bots/${id}/backtests`);
  }, []);

  const startTestRun = useCallback(
    async (botId: number, params: StartTestRunRequest = {}): Promise<TestRun> => {
      const data = await apiPost<TestRun>(`/bots/${botId}/test-runs`, params);
      await fetchBots();
      return data;
    },
    [fetchBots],
  );

  const stopTestRun = useCallback(
    async (botId: number, runId: number): Promise<TestRun> => {
      const data = await apiPost<TestRun>(`/bots/${botId}/test-runs/${runId}/stop`);
      await fetchBots();
      return data;
    },
    [fetchBots],
  );

  const fetchTestRuns = useCallback(async (botId: number): Promise<TestRun[]> => {
    return await apiGet<TestRun[]>(`/bots/${botId}/test-runs`);
  }, []);

  return {
    bots,
    isLoading,
    error,
    fetchBots,
    createBot,
    updateBot,
    deleteBot,
    startBot,
    stopBot,
    runBacktest,
    fetchBacktests,
    startTestRun,
    stopTestRun,
    fetchTestRuns,
  };
}
