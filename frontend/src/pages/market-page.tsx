import { useEffect, useRef, useState } from 'react';
import { useMarketData } from '@/hooks/use-market-data';
import { usePairInfo } from '@/hooks/use-pair-info';
import { useSettings } from '@/hooks/use-settings';
import { CANDLE_INTERVALS } from '@/lib/constants';
import { getRefreshRate } from '@/lib/refresh-rate';
import { PairSelector } from '@/components/market/pair-selector';
import { CandlestickChart, type CandlestickChartHandle } from '@/components/market/candlestick-chart';
import { RsiPanel } from '@/components/market/rsi-panel';
import { OrderBookWidget } from '@/components/market/order-book-widget';
import { LoadingSkeleton } from '@/components/shared/loading-skeleton';
import { ErrorBanner } from '@/components/shared/error-banner';

export function MarketPage() {
  const { data: settings } = useSettings();
  const { ohlc, isLoading, error, getOhlc } = useMarketData();
  const { fetchPairInfo } = usePairInfo();

  const initialPair = 'BTC/USD';

  const mainChartRef = useRef<CandlestickChartHandle>(null);
  const [pair, setPair] = useState(initialPair);
  const [interval, setInterval_] = useState(CANDLE_INTERVALS[1]); // 5m default

  useEffect(() => {
    void fetchPairInfo(pair);
  }, [pair, fetchPairInfo]);

  // Fetch on change + auto-refresh at configured rate
  useEffect(() => {
    void getOhlc(pair, interval);
    const timer = window.setInterval(() => void getOhlc(pair, interval), getRefreshRate());
    return () => window.clearInterval(timer);
  }, [pair, interval, getOhlc]);

  return (
    <div className="space-y-6">
      <PairSelector
        pair={pair}
        interval={interval}
        onPairChange={setPair}
        onIntervalChange={setInterval_}
      />

      {error && <ErrorBanner message={error} />}

      <div className="grid grid-cols-[1fr_280px] gap-6">
        <div className="space-y-4">
          {isLoading && !ohlc ? (
            <LoadingSkeleton variant="chart" />
          ) : (
            <>
              <CandlestickChart
                ref={mainChartRef}
                candles={ohlc ?? []}
                bbPeriod={settings?.bb_period}
                bbStdDev={settings?.bb_std_dev}
              />
              <RsiPanel candles={ohlc ?? []} period={settings?.rsi_period} mainChartRef={mainChartRef} />
            </>
          )}
        </div>
        <OrderBookWidget pair={pair} />
      </div>
    </div>
  );
}
