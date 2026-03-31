import { useEffect, useMemo, useRef, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { PositionsTable } from '@/components/dashboard/positions-table';
import { RecentTradesTable } from '@/components/dashboard/recent-trades-table';
import { DailyPnlCard } from '@/components/dashboard/daily-pnl-card';
import { useTrades } from '@/hooks/use-trades';
import { apiGet } from '@/lib/api';
import { getRefreshRate } from '@/lib/refresh-rate';
import { cn, formatCurrency, formatPercentage, formatPnl, formatTimestamp } from '@/lib/utils';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import type { Position } from '@/hooks/use-positions';
import type { TradeResponse } from '@/types/trade';

function tradeToPosition(t: TradeResponse): Position {
  return {
    pair: t.pair,
    strategy: t.strategy,
    entry_price: t.entry_price,
    current_price: t.entry_price,
    unrealised_pnl: 0,
    quantity: t.quantity,
    opened_at: t.opened_at,
    paper: t.paper,
    tradeId: t.id,
    direction: t.direction,
  };
}

export function DashboardPage() {
  const { data: openTradesData, refetch: refetchTrades } = useTrades({ status: 'open', per_page: 100 });
  const { data: closedTradesData } = useTrades({ status: 'closed', per_page: 50 });

  const [currentPrices, setCurrentPrices] = useState<Record<string, number>>({});
  const pairsRef = useRef<string[]>([]);

  const [paperStartDate, setPaperStartDate] = useState('');
  const [paperEndDate, setPaperEndDate] = useState('');

  const paperPositions = useMemo<Position[]>(() => {
    if (!openTradesData) return [];
    return openTradesData.items
      .filter((t) => t.paper)
      .map((t) => {
        const livePrice = currentPrices[t.pair];
        const current_price = livePrice ?? t.entry_price;
        const isLong = t.direction === 'long';
        const unrealised_pnl = isLong
          ? (current_price - t.entry_price) * t.quantity
          : (t.entry_price - current_price) * t.quantity;
        return {
          ...tradeToPosition(t),
          current_price,
          unrealised_pnl,
        };
      });
  }, [openTradesData, currentPrices]);

  const paperClosedTrades = useMemo<TradeResponse[]>(() => {
    if (!closedTradesData) return [];
    return closedTradesData.items.filter((t) => t.paper === true);
  }, [closedTradesData]);

  const filteredPaperTrades = useMemo<TradeResponse[]>(() => {
    return paperClosedTrades.filter((t) => {
      if (!t.closed_at) return false;
      const closedDate = t.closed_at.slice(0, 10); // YYYY-MM-DD
      if (paperStartDate && closedDate < paperStartDate) return false;
      if (paperEndDate && closedDate > paperEndDate) return false;
      return true;
    });
  }, [paperClosedTrades, paperStartDate, paperEndDate]);

  const paperStats = useMemo(() => {
    const count = filteredPaperTrades.length;
    const wins = filteredPaperTrades.filter((t) => (t.pnl ?? 0) > 0).length;
    const winRate = count > 0 ? (wins / count) * 100 : 0;
    const totalPnl = filteredPaperTrades.reduce((sum, t) => sum + (t.pnl ?? 0), 0);
    return { count, winRate, totalPnl };
  }, [filteredPaperTrades]);

  // Keep a ref of unique pairs so the interval callback always sees the latest list
  useEffect(() => {
    if (!openTradesData) return;
    pairsRef.current = [
      ...new Set(openTradesData.items.filter((t) => t.paper).map((t) => t.pair)),
    ];
  }, [openTradesData]);

  // Poll ticker every 2 seconds for each unique paper pair
  useEffect(() => {
    const fetchPrices = async () => {
      const pairs = pairsRef.current;
      if (pairs.length === 0) return;

      await Promise.allSettled(
        pairs.map(async (pair) => {
          try {
            const ticker = await apiGet<Record<string, unknown>>(`/market/ticker?pair=${encodeURIComponent(pair)}`);
            // Kraken returns {pair_key: {c: [last_price, ...], ...}}
            for (const pairData of Object.values(ticker)) {
              if (pairData && typeof pairData === 'object' && 'c' in pairData) {
                const c = (pairData as { c: string[] }).c;
                if (c && c[0]) {
                  const price = parseFloat(c[0]);
                  if (!isNaN(price)) {
                    setCurrentPrices((prev) => ({ ...prev, [pair]: price }));
                  }
                }
                break;
              }
            }
          } catch {
            // Silently ignore ticker errors — stale price is fine
          }
        }),
      );
    };

    void fetchPrices();
    const interval = setInterval(() => void fetchPrices(), getRefreshRate());
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex gap-6">
        <Card className="flex-1">
          <CardHeader>
            <CardTitle><h3 className="font-display text-xl font-semibold uppercase">OPEN POSITIONS</h3></CardTitle>
          </CardHeader>
          <CardContent>
            <PositionsTable />
          </CardContent>
        </Card>
        <div className="w-72 shrink-0">
          <DailyPnlCard />
        </div>
      </div>

      {paperPositions.length > 0 && (
        <Card className="border-l-4 border-l-[#FF6B35]">
          <CardHeader>
            <CardTitle>
              <div className="flex items-center gap-3">
                <h3 className="font-display text-xl font-semibold uppercase">PAPER POSITIONS</h3>
                <span className="rounded-md bg-[#FF6B35]/20 px-2 py-0.5 font-mono text-xs font-semibold uppercase tracking-widest text-[#FF6B35]">
                  PAPER
                </span>
              </div>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <PositionsTable positions={paperPositions} variant="paper" onTradeClose={refetchTrades} />
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle><h3 className="font-display text-xl font-semibold uppercase">RECENT TRADES</h3></CardTitle>
        </CardHeader>
        <CardContent>
          <RecentTradesTable />
        </CardContent>
      </Card>

      {paperClosedTrades.length > 0 && (
        <Card className="border-l-4 border-l-[#FF6B35]">
          <CardHeader>
            <CardTitle>
              <div className="flex items-center gap-3">
                <h3 className="font-display text-xl font-semibold uppercase">PAPER TRADE HISTORY</h3>
                <span className="rounded-md bg-[#FF6B35]/20 px-2 py-0.5 font-mono text-xs font-semibold uppercase tracking-widest text-[#FF6B35]">
                  PAPER
                </span>
              </div>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex gap-3">
              <div className="rounded-xl bg-[#1A1A1A] p-3">
                <p className="text-xs text-[#777777]">TOTAL PAPER TRADES</p>
                <p className="font-mono text-sm font-semibold text-[#FFFFFF]">{paperStats.count}</p>
              </div>
              <div className="rounded-xl bg-[#1A1A1A] p-3">
                <p className="text-xs text-[#777777]">WIN RATE</p>
                <p className="font-mono text-sm font-semibold text-[#FFFFFF]">{paperStats.winRate.toFixed(1)}%</p>
              </div>
              <div className="rounded-xl bg-[#1A1A1A] p-3">
                <p className="text-xs text-[#777777]">TOTAL P&amp;L</p>
                <p className={cn('font-mono text-sm font-semibold', paperStats.totalPnl > 0 ? 'text-[#00D4AA]' : paperStats.totalPnl < 0 ? 'text-[#FF4444]' : 'text-[#FFFFFF]')}>
                  {formatPnl(paperStats.totalPnl)}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="space-y-1">
                <label className="text-xs text-[#777777]" htmlFor="paper-start">From</label>
                <input
                  id="paper-start"
                  type="date"
                  value={paperStartDate}
                  onChange={(e) => setPaperStartDate(e.target.value)}
                  className="rounded-lg border border-[#333333] bg-[#1A1A1A] px-3 py-1.5 text-xs text-[#FFFFFF]"
                />
              </div>
              <div className="space-y-1">
                <label className="text-xs text-[#777777]" htmlFor="paper-end">To</label>
                <input
                  id="paper-end"
                  type="date"
                  value={paperEndDate}
                  onChange={(e) => setPaperEndDate(e.target.value)}
                  className="rounded-lg border border-[#333333] bg-[#1A1A1A] px-3 py-1.5 text-xs text-[#FFFFFF]"
                />
              </div>
              {(paperStartDate || paperEndDate) && (
                <button
                  type="button"
                  onClick={() => { setPaperStartDate(''); setPaperEndDate(''); }}
                  className="mt-4 text-xs text-[#FF6B35] hover:underline"
                >
                  Clear
                </button>
              )}
            </div>

            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Pair</TableHead>
                  <TableHead>Strategy</TableHead>
                  <TableHead>Direction</TableHead>
                  <TableHead className="text-right">Qty</TableHead>
                  <TableHead className="text-right">Entry</TableHead>
                  <TableHead className="text-right">Exit</TableHead>
                  <TableHead className="text-right">P&amp;L</TableHead>
                  <TableHead className="text-right">P&amp;L %</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredPaperTrades.map((t) => (
                  <TableRow key={t.id}>
                    <TableCell>{t.closed_at ? formatTimestamp(t.closed_at) : '\u2014'}</TableCell>
                    <TableCell className="font-medium">{t.pair}</TableCell>
                    <TableCell>{t.strategy}</TableCell>
                    <TableCell>
                      <span className={cn('rounded px-1.5 py-0.5 text-[10px] font-bold uppercase', (t.direction ?? 'short') === 'long' ? 'bg-[#00D4AA]/20 text-[#00D4AA]' : 'bg-[#FF4444]/20 text-[#FF4444]')}>
                        {(t.direction ?? 'short') === 'long' ? 'LONG' : 'SHORT'}
                      </span>
                    </TableCell>
                    <TableCell className="text-right font-mono text-xs">{t.quantity}</TableCell>
                    <TableCell className="text-right">{formatCurrency(t.entry_price)}</TableCell>
                    <TableCell className="text-right">
                      {t.exit_price != null ? formatCurrency(t.exit_price) : '\u2014'}
                    </TableCell>
                    <TableCell
                      className={cn(
                        'text-right font-medium',
                        t.pnl != null && t.pnl > 0 ? 'text-[#00D4AA]' : t.pnl != null && t.pnl < 0 ? 'text-[#FF4444]' : '',
                      )}
                    >
                      {t.pnl != null ? formatPnl(t.pnl) : '\u2014'}
                    </TableCell>
                    <TableCell
                      className={cn(
                        'text-right',
                        t.pnl_percentage != null && t.pnl_percentage > 0 ? 'text-[#00D4AA]' : t.pnl_percentage != null && t.pnl_percentage < 0 ? 'text-[#FF4444]' : '',
                      )}
                    >
                      {t.pnl_percentage != null ? formatPercentage(t.pnl_percentage) : '\u2014'}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
