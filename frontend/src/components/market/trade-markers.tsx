import { useEffect, useRef } from 'react';
import { createSeriesMarkers, type ISeriesApi, type ISeriesMarkersPluginApi, type SeriesMarker, type Time } from 'lightweight-charts';
import { useTrades } from '@/hooks/use-trades';

interface TradeMarkersProps {
  pair: string;
  candleSeries: ISeriesApi<'Candlestick'> | null;
}

export function TradeMarkers({ pair, candleSeries }: TradeMarkersProps) {
  const { data } = useTrades({ pair, per_page: 50 });
  const markersPluginRef = useRef<ISeriesMarkersPluginApi<Time> | null>(null);

  useEffect(() => {
    if (!candleSeries) return;

    const plugin = createSeriesMarkers(candleSeries, []);
    markersPluginRef.current = plugin;

    return () => {
      plugin.detach();
      markersPluginRef.current = null;
    };
  }, [candleSeries]);

  useEffect(() => {
    if (!markersPluginRef.current || !data) return;

    const markers: SeriesMarker<Time>[] = [];

    for (const trade of data.items) {
      const entryTime = Math.floor(new Date(trade.opened_at).getTime() / 1000) as unknown as Time;
      markers.push({
        time: entryTime,
        position: 'belowBar',
        color: '#22c55e',
        shape: 'arrowUp',
        text: 'Entry',
      });

      if (trade.closed_at) {
        const exitTime = Math.floor(new Date(trade.closed_at).getTime() / 1000) as unknown as Time;
        markers.push({
          time: exitTime,
          position: 'aboveBar',
          color: '#ef4444',
          shape: 'arrowDown',
          text: 'Exit',
        });
      }
    }

    markers.sort((a, b) => (a.time as number) - (b.time as number));
    markersPluginRef.current.setMarkers(markers);
  }, [data]);

  return null;
}
