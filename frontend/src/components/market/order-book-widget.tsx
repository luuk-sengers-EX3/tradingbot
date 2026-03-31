import { useEffect } from 'react';
import { useMarketData } from '@/hooks/use-market-data';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { LoadingSkeleton } from '@/components/shared/loading-skeleton';
import { formatPrice } from '@/lib/utils';
import { getPriceDecimals, getQtyDecimals } from '@/hooks/use-pair-info';
import { getRefreshRate } from '@/lib/refresh-rate';

interface OrderBookWidgetProps {
  pair: string;
}

export function OrderBookWidget({ pair }: OrderBookWidgetProps) {
  const { orderbook, isLoading, getOrderbook } = useMarketData();

  useEffect(() => {
    void getOrderbook(pair);
    const interval = setInterval(() => void getOrderbook(pair), getRefreshRate());
    return () => clearInterval(interval);
  }, [pair, getOrderbook]);

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle><span className="font-display text-sm font-semibold uppercase">ORDER BOOK</span></CardTitle>
      </CardHeader>
      <CardContent>
        {isLoading && !orderbook && <LoadingSkeleton variant="table-row" count={5} />}
        {orderbook && (
          <div className="grid grid-cols-2 gap-4 text-xs">
            <div>
              <div className="mb-2 font-medium text-[#00D4AA]">Bids</div>
              {orderbook.bids.slice(0, 10).map((b, i) => (
                <div key={i} className="flex justify-between py-0.5">
                  <span className="text-[#00D4AA]">{formatPrice(b.price, 'USD', getPriceDecimals(pair))}</span>
                  <span className="text-muted-foreground">{b.volume.toFixed(getQtyDecimals(pair))}</span>
                </div>
              ))}
            </div>
            <div>
              <div className="mb-2 font-medium text-[#FF4444]">Asks</div>
              {orderbook.asks.slice(0, 10).map((a, i) => (
                <div key={i} className="flex justify-between py-0.5">
                  <span className="text-[#FF4444]">{formatPrice(a.price, 'USD', getPriceDecimals(pair))}</span>
                  <span className="text-muted-foreground">{a.volume.toFixed(getQtyDecimals(pair))}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
