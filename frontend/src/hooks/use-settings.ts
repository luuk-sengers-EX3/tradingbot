import { useCallback, useEffect, useState } from 'react';
import { apiGet, apiPut, apiPost } from '@/lib/api';
import type { SettingsResponse, SettingsUpdate } from '@/types/settings';

interface UseSettingsReturn {
  data: SettingsResponse | null;
  isLoading: boolean;
  error: string | null;
  refetch: () => Promise<void>;
  saveSettings: (update: SettingsUpdate) => Promise<void>;
  testConnection: () => Promise<{ success: boolean; message: string }>;
}

export function useSettings(): UseSettingsReturn {
  const [data, setData] = useState<SettingsResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSettings = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const result = await apiGet<SettingsResponse>('/settings');
      setData(result);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to fetch settings';
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchSettings();
  }, [fetchSettings]);

  const saveSettings = useCallback(
    async (update: SettingsUpdate) => {
      try {
        setError(null);
        const result = await apiPut<SettingsResponse>('/settings', update);
        setData(result);
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Failed to save settings';
        setError(message);
        throw err;
      }
    },
    [],
  );

  const testConnection = useCallback(async () => {
    try {
      setError(null);
      const result = await apiPost<{ success: boolean; message: string }>('/settings/test-connection');
      return result;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Connection test failed';
      setError(message);
      throw err;
    }
  }, []);

  return { data, isLoading, error, refetch: fetchSettings, saveSettings, testConnection };
}
