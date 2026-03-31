import { createContext, useContext, useEffect, useState, useCallback } from 'react';
import type { ReactNode } from 'react';
import { apiGet } from '@/lib/api';

interface CurrencyContextValue {
  currency: string;
  rate: number;
  convert: (amount: number) => number;
  format: (amount: number) => string;
  setCurrency: (c: string) => void;
}

const CurrencyContext = createContext<CurrencyContextValue>({
  currency: 'USD',
  rate: 1,
  convert: (n) => n,
  format: (n) => `$${n.toFixed(2)}`,
  setCurrency: () => {},
});

export function CurrencyProvider({
  children,
  initialCurrency = 'USD',
}: {
  children: ReactNode;
  initialCurrency?: string;
}) {
  const [currency, setCurrencyState] = useState(initialCurrency);
  const [rate, setRate] = useState(1);

  const fetchRate = useCallback(async (toCurrency: string) => {
    if (toCurrency === 'USD') {
      setRate(1);
      return;
    }
    try {
      const data = await apiGet<{ from: string; to: string; rate: number }>(
        '/market/exchange-rate',
        { from: 'USD', to: toCurrency },
      );
      setRate(data.rate);
    } catch {
      setRate(toCurrency === 'EUR' ? 0.92 : 1);
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void fetchRate(currency);
    const interval = setInterval(() => void fetchRate(currency), 60_000);
    return () => clearInterval(interval);
  }, [currency, fetchRate]);

  const setCurrency = useCallback((c: string) => {
    setCurrencyState(c);
  }, []);

  const convert = useCallback((amount: number) => amount * rate, [rate]);

  const format = useCallback(
    (amount: number) => {
      const converted = amount * rate;
      const symbol = currency === 'EUR' ? '€' : '$';
      return `${symbol}${Math.abs(converted).toFixed(2)}${converted < 0 ? ' (loss)' : ''}`;
    },
    [currency, rate],
  );

  return (
    <CurrencyContext.Provider value={{ currency, rate, convert, format, setCurrency }}>
      {children}
    </CurrencyContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useCurrency() {
  return useContext(CurrencyContext);
}
