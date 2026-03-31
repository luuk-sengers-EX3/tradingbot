import { useCallback, useState } from 'react';
import { apiGet } from '@/lib/api';
import type { OhlcCandle, OrderBook, TickerData } from '@/types/market';

interface UseMarketDataReturn {
  ohlc: OhlcCandle[] | null;
  orderbook: OrderBook | null;
  ticker: TickerData | null;
  isLoading: boolean;
  error: string | null;
  getOhlc: (pair: string, interval: number) => Promise<void>;
  getOrderbook: (pair: string) => Promise<void>;
  getTicker: (pair: string) => Promise<void>;
}

export function useMarketData(): UseMarketDataReturn {
  const [ohlc, setOhlc] = useState<OhlcCandle[] | null>(null);
  const [orderbook, setOrderbook] = useState<OrderBook | null>(null);
  const [ticker, setTicker] = useState<TickerData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const getOhlc = useCallback(async (pair: string, interval: number) => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await apiGet<OhlcCandle[]>('/market/ohlc', { pair, interval });
      setOhlc(data);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to fetch OHLC data';
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const getOrderbook = useCallback(async (pair: string) => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await apiGet<OrderBook>('/market/orderbook', { pair });
      setOrderbook(data);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to fetch order book';
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const getTicker = useCallback(async (pair: string) => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await apiGet<TickerData>('/market/ticker', { pair });
      setTicker(data);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to fetch ticker data';
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  return { ohlc, orderbook, ticker, isLoading, error, getOhlc, getOrderbook, getTicker };
}
