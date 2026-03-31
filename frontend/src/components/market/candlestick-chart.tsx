import { useEffect, useRef, useImperativeHandle, forwardRef } from 'react';
import {
  createChart,
  CandlestickSeries,
  LineSeries,
  type IChartApi,
  type ISeriesApi,
  type CandlestickData,
  type LineData,
  ColorType,
} from 'lightweight-charts';
import { calculateBollingerBands } from '@/lib/indicators';
import type { OhlcCandle } from '@/types/market';

interface CandlestickChartProps {
  candles: OhlcCandle[];
  bbPeriod?: number;
  bbStdDev?: number;
}

export interface CandlestickChartHandle {
  getChart: () => IChartApi | null;
}

export const CandlestickChart = forwardRef<CandlestickChartHandle, CandlestickChartProps>(
  function CandlestickChart({ candles, bbPeriod = 20, bbStdDev = 2 }, ref) {
    const containerRef = useRef<HTMLDivElement>(null);
    const chartRef = useRef<IChartApi | null>(null);
    const candleSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
    const bbUpperRef = useRef<ISeriesApi<'Line'> | null>(null);
    const bbLowerRef = useRef<ISeriesApi<'Line'> | null>(null);
    const initialFitDone = useRef(false);

    useImperativeHandle(ref, () => ({
      getChart: () => chartRef.current,
    }));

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
        height: 400,
        timeScale: { borderColor: '#2D2D2D' },
        rightPriceScale: { borderColor: '#2D2D2D' },
      });

      chartRef.current = chart;

      const candleSeries = chart.addSeries(CandlestickSeries, {
        upColor: '#00D4AA',
        downColor: '#FF4444',
        borderUpColor: '#00D4AA',
        borderDownColor: '#FF4444',
        wickUpColor: '#00D4AA',
        wickDownColor: '#FF4444',
      });
      candleSeriesRef.current = candleSeries;

      const bbUpper = chart.addSeries(LineSeries, { color: '#FF6B35', lineWidth: 1 });
      const bbLower = chart.addSeries(LineSeries, { color: '#FF6B35', lineWidth: 1 });
      bbUpperRef.current = bbUpper;
      bbLowerRef.current = bbLower;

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

    useEffect(() => {
      if (!candleSeriesRef.current || !bbUpperRef.current || !bbLowerRef.current) return;
      if (candles.length === 0) return;

      const candleData: CandlestickData[] = candles.map((c) => ({
        time: c.time as CandlestickData['time'],
        open: c.open,
        high: c.high,
        low: c.low,
        close: c.close,
      }));
      candleSeriesRef.current.setData(candleData);

      const closes = candles.map((c) => c.close);
      const bb = calculateBollingerBands(closes, bbPeriod, bbStdDev);

      const upperData: LineData[] = [];
      const lowerData: LineData[] = [];
      for (let i = 0; i < candles.length; i++) {
        if (!isNaN(bb.upper[i])) {
          upperData.push({ time: candles[i].time as LineData['time'], value: bb.upper[i] });
        }
        if (!isNaN(bb.lower[i])) {
          lowerData.push({ time: candles[i].time as LineData['time'], value: bb.lower[i] });
        }
      }
      bbUpperRef.current.setData(upperData);
      bbLowerRef.current.setData(lowerData);

      if (!initialFitDone.current) {
        chartRef.current?.timeScale().fitContent();
        initialFitDone.current = true;
      }
    }, [candles, bbPeriod, bbStdDev]);

    return <div ref={containerRef} className="w-full rounded-lg" />;
  },
);
