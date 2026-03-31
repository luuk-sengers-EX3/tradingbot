import { useEffect, useRef } from 'react';
import { createChart, LineSeries, type IChartApi, type ISeriesApi, type LineData, ColorType } from 'lightweight-charts';
import { calculateRSI } from '@/lib/indicators';
import type { OhlcCandle } from '@/types/market';
import type { CandlestickChartHandle } from '@/components/market/candlestick-chart';

interface RsiPanelProps {
  candles: OhlcCandle[];
  period?: number;
  mainChartRef?: React.RefObject<CandlestickChartHandle | null>;
}

export function RsiPanel({ candles, period = 14, mainChartRef }: RsiPanelProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<'Line'> | null>(null);
  const initialFitDone = useRef(false);
  const isSyncing = useRef(false);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: '#1A1A1A' },
        textColor: '#777777',
      },
      grid: {
        vertLines: { color: '#2D2D2D' },
        horzLines: { color: '#2D2D2D' },
      },
      width: containerRef.current.clientWidth,
      height: 150,
      timeScale: { borderColor: '#2D2D2D' },
      rightPriceScale: { borderColor: '#2D2D2D' },
    });

    chartRef.current = chart;

    const series = chart.addSeries(LineSeries, { color: '#FF6B35', lineWidth: 2 });
    seriesRef.current = series;

    series.createPriceLine({ price: 70, color: '#FF4444', lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: '70' });
    series.createPriceLine({ price: 50, color: '#64748b', lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: '50' });

    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        chart.applyOptions({ width: entry.contentRect.width });
      }
    });
    resizeObserver.observe(containerRef.current);

    return () => {
      resizeObserver.disconnect();
      chart.remove();
    };
  }, []);

  // Sync time scales: main chart → RSI
  useEffect(() => {
    const mainChart = mainChartRef?.current?.getChart();
    const rsiChart = chartRef.current;
    if (!mainChart || !rsiChart) return;

    const syncRsiFromMain = () => {
      if (isSyncing.current) return;
      isSyncing.current = true;
      const range = mainChart.timeScale().getVisibleLogicalRange();
      if (range) {
        rsiChart.timeScale().setVisibleLogicalRange(range);
      }
      isSyncing.current = false;
    };

    const syncMainFromRsi = () => {
      if (isSyncing.current) return;
      isSyncing.current = true;
      const range = rsiChart.timeScale().getVisibleLogicalRange();
      if (range) {
        mainChart.timeScale().setVisibleLogicalRange(range);
      }
      isSyncing.current = false;
    };

    mainChart.timeScale().subscribeVisibleLogicalRangeChange(syncRsiFromMain);
    rsiChart.timeScale().subscribeVisibleLogicalRangeChange(syncMainFromRsi);

    // Initial sync
    syncRsiFromMain();

    return () => {
      try {
        mainChart.timeScale().unsubscribeVisibleLogicalRangeChange(syncRsiFromMain);
      } catch { /* chart may already be disposed */ }
      try {
        rsiChart.timeScale().unsubscribeVisibleLogicalRangeChange(syncMainFromRsi);
      } catch { /* chart may already be disposed */ }
    };
  }, [mainChartRef, candles]);

  useEffect(() => {
    if (!seriesRef.current || candles.length === 0) return;

    const closes = candles.map((c) => c.close);
    const rsi = calculateRSI(closes, period);

    const rsiData: LineData[] = [];
    for (let i = 0; i < candles.length; i++) {
      if (!isNaN(rsi[i])) {
        rsiData.push({ time: candles[i].time as LineData['time'], value: rsi[i] });
      }
    }
    seriesRef.current.setData(rsiData);
    if (!initialFitDone.current) {
      chartRef.current?.timeScale().fitContent();
      initialFitDone.current = true;
    }
  }, [candles, period]);

  return (
    <div>
      <h4 className="mb-1 text-sm font-medium text-muted-foreground">RSI ({period})</h4>
      <div ref={containerRef} className="w-full rounded-lg" />
    </div>
  );
}
