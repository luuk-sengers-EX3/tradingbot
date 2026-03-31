import { useCallback, useRef, useState } from 'react';
import { apiGet } from '@/lib/api';

export interface PairInfo {
  pair: string;
  pair_decimals: number;
  lot_decimals: number;
  ordermin: string;
}

const cache: Record<string, PairInfo> = {};

/** Default precision when pair info hasn't loaded yet */
const DEFAULTS: Record<string, { price: number; qty: number }> = {
  'XBT/USD': { price: 1, qty: 8 },
  'BTC/USD': { price: 1, qty: 8 },
  'ETH/USD': { price: 2, qty: 8 },
  'ADA/USD': { price: 6, qty: 0 },
  'SOL/USD': { price: 4, qty: 8 },
  'DOT/USD': { price: 4, qty: 8 },
  'XRP/USD': { price: 5, qty: 0 },
  'DOGE/USD': { price: 5, qty: 0 },
};

export function getPriceDecimals(pair: string): number {
  const info = cache[pair];
  if (info) return info.pair_decimals;
  return DEFAULTS[pair]?.price ?? 2;
}

export function getQtyDecimals(pair: string): number {
  const info = cache[pair];
  if (info) return info.lot_decimals;
  return DEFAULTS[pair]?.qty ?? 4;
}

export function usePairInfo() {
  const [info, setInfo] = useState<PairInfo | null>(null);
  const fetching = useRef<Record<string, boolean>>({});

  const fetchPairInfo = useCallback(async (pair: string) => {
    if (cache[pair]) {
      setInfo(cache[pair]);
      return cache[pair];
    }
    if (fetching.current[pair]) return null;
    fetching.current[pair] = true;
    try {
      const data = await apiGet<PairInfo>(`/market/pair-info?pair=${encodeURIComponent(pair)}`);
      cache[pair] = data;
      setInfo(data);
      return data;
    } catch {
      return null;
    } finally {
      fetching.current[pair] = false;
    }
  }, []);

  return { info, fetchPairInfo, getPriceDecimals, getQtyDecimals };
}
