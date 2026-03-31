import { useState } from 'react';
import { usePositions, type Position } from '@/hooks/use-positions';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { EmptyState } from '@/components/shared/empty-state';
import { LoadingSkeleton } from '@/components/shared/loading-skeleton';
import { formatCurrency, formatPercentage, formatQuantity, formatTimestamp } from '@/lib/utils';
import { getPriceDecimals, getQtyDecimals } from '@/hooks/use-pair-info';
import { cn } from '@/lib/utils';
import { apiPost } from '@/lib/api';
import { Layers } from 'lucide-react';

interface CloseTradeResult {
  id: number;
  pair: string;
  exit_price: number;
  pnl: number;
  status: string;
}

interface PositionsTableProps {
  /** When provided the table renders these positions instead of fetching via the hook. */
  positions?: Position[];
  variant?: 'default' | 'paper';
  /** Called after a trade is successfully closed — use to refetch the trade list. */
  onTradeClose?: () => void | Promise<void>;
}

function computeNotional(p: Position): number {
  return p.entry_price * p.quantity;
}

function computePnlPct(p: Position): number {
  const notional = computeNotional(p);
  if (notional === 0) return 0;
  return (p.unrealised_pnl / notional) * 100;
}

function isMarginPosition(p: Position): boolean {
  return (
    (p.market_type != null && p.market_type !== 'spot') ||
    (p.leverage != null && p.leverage > 1)
  );
}

export function PositionsTable({ positions: externalPositions, variant = 'default', onTradeClose }: PositionsTableProps) {
  const { positions: wsPositions, isLoading } = usePositions();
  const [closingIds, setClosingIds] = useState<Set<number>>(new Set());

  const positions = externalPositions ?? wsPositions;

  // Determine whether any position is margin/futures — if not, hide the margin-specific columns.
  const hasMarginPositions = positions.some(isMarginPosition);

  const handleClose = async (tradeId: number) => {
    setClosingIds((prev) => new Set(prev).add(tradeId));
    try {
      await apiPost<CloseTradeResult>(`/trades/${tradeId}/close`);
      await onTradeClose?.();
    } catch {
      // Errors are not surfaced here — a toast library could be wired in if desired
    } finally {
      setClosingIds((prev) => {
        const next = new Set(prev);
        next.delete(tradeId);
        return next;
      });
    }
  };

  if (!externalPositions && isLoading) return <LoadingSkeleton variant="table-row" count={3} />;

  if (positions.length === 0) {
    return (
      <EmptyState
        icon={Layers}
        title={variant === 'paper' ? 'No paper positions' : 'No open positions'}
        description={variant === 'paper' ? 'Run a test to generate paper positions.' : 'Start the bot to begin trading.'}
      />
    );
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Pair</TableHead>
          <TableHead>Direction</TableHead>
          <TableHead className="text-right">Size (qty)</TableHead>
          <TableHead className="text-right">Size (USD)</TableHead>
          {hasMarginPositions && <TableHead className="text-right">Leverage</TableHead>}
          <TableHead className="text-right">Entry Price</TableHead>
          <TableHead className="text-right">Mark Price</TableHead>
          {hasMarginPositions && <TableHead className="text-right">Liq. Price</TableHead>}
          <TableHead className="text-right">SL</TableHead>
          <TableHead className="text-right">TP</TableHead>
          <TableHead className="text-right">Unrealised P&amp;L ($)</TableHead>
          <TableHead className="text-right">Unrealised P&amp;L (%)</TableHead>
          {hasMarginPositions && <TableHead className="text-right">Margin</TableHead>}
          <TableHead>Opened At</TableHead>
          {variant === 'paper' && <TableHead />}
        </TableRow>
      </TableHeader>
      <TableBody>
        {positions.map((p) => {
          const rowKey = p.tradeId != null ? String(p.tradeId) : `${p.pair}-${p.opened_at}`;
          const isClosing = p.tradeId != null && closingIds.has(p.tradeId);
          const notional = computeNotional(p);
          const pnlPct = computePnlPct(p);
          const pnlPositive = p.unrealised_pnl > 0;
          const pnlNegative = p.unrealised_pnl < 0;
          const isMargin = isMarginPosition(p);
          const priceDecimals = getPriceDecimals(p.pair);
          const qtyDecimals = getQtyDecimals(p.pair);

          return (
            <TableRow key={rowKey}>
              {/* Pair — strategy shown as muted subtitle */}
              <TableCell className="font-medium">
                <div className="flex flex-col gap-0.5">
                  <span>{p.pair}</span>
                  {p.strategy && (
                    <span className="text-[10px] text-muted-foreground leading-none">{p.strategy}</span>
                  )}
                </div>
              </TableCell>

              {/* Direction badge */}
              <TableCell>
                <span
                  className={cn(
                    'rounded px-1.5 py-0.5 text-[10px] font-bold uppercase',
                    p.direction === 'long'
                      ? 'bg-[#00D4AA]/20 text-[#00D4AA]'
                      : 'bg-[#FF4444]/20 text-[#FF4444]',
                  )}
                >
                  {p.direction === 'long' ? 'LONG' : 'SHORT'}
                </span>
              </TableCell>

              {/* Size (qty) */}
              <TableCell className="text-right">
                {formatQuantity(p.quantity, qtyDecimals)}
              </TableCell>

              {/* Size (USD) — notional value */}
              <TableCell className="text-right">
                {formatCurrency(notional, 'USD', 2)}
              </TableCell>

              {/* Leverage — margin/futures only */}
              {hasMarginPositions && (
                <TableCell className="text-right">
                  {isMargin && p.leverage != null ? `${p.leverage}x` : '1x'}
                </TableCell>
              )}

              {/* Entry Price */}
              <TableCell className="text-right">
                {formatCurrency(p.entry_price, 'USD', priceDecimals)}
              </TableCell>

              {/* Mark Price (current_price from WS) */}
              <TableCell className="text-right">
                {formatCurrency(p.current_price, 'USD', priceDecimals)}
              </TableCell>

              {/* Liq. Price — margin/futures only */}
              {hasMarginPositions && (
                <TableCell className="text-right">
                  {isMargin && p.liq_price != null
                    ? formatCurrency(p.liq_price, 'USD', priceDecimals)
                    : '—'}
                </TableCell>
              )}

              {/* SL Price */}
              <TableCell className="text-right text-[#FF4444]">
                {p.stop_loss_price != null
                  ? formatCurrency(p.stop_loss_price, 'USD', priceDecimals)
                  : '—'}
              </TableCell>

              {/* TP Price */}
              <TableCell className="text-right text-[#00D4AA]">
                {p.take_profit_price != null
                  ? formatCurrency(p.take_profit_price, 'USD', priceDecimals)
                  : '—'}
              </TableCell>

              {/* Unrealised P&L ($) */}
              <TableCell
                className={cn(
                  'text-right font-medium',
                  pnlPositive ? 'text-[#00D4AA]' : pnlNegative ? 'text-[#FF4444]' : '',
                )}
              >
                {formatCurrency(p.unrealised_pnl)}
              </TableCell>

              {/* Unrealised P&L (%) */}
              <TableCell
                className={cn(
                  'text-right font-medium',
                  pnlPositive ? 'text-[#00D4AA]' : pnlNegative ? 'text-[#FF4444]' : '',
                )}
              >
                {formatPercentage(pnlPct)}
              </TableCell>

              {/* Margin — margin/futures only */}
              {hasMarginPositions && (
                <TableCell className="text-right">
                  {isMargin && p.margin != null
                    ? formatCurrency(p.margin, 'USD', 2)
                    : '—'}
                </TableCell>
              )}

              {/* Opened At */}
              <TableCell>{formatTimestamp(p.opened_at)}</TableCell>

              {/* Close button — paper variant only */}
              {variant === 'paper' && (
                <TableCell className="text-right">
                  {p.tradeId != null && (
                    <button
                      onClick={() => void handleClose(p.tradeId!)}
                      disabled={isClosing}
                      className="bg-[#3D2020] text-[#FF4444] rounded-2xl text-xs px-3 py-1 hover:bg-[#4D2828] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                    >
                      {isClosing ? 'Closing…' : 'Close'}
                    </button>
                  )}
                </TableCell>
              )}
            </TableRow>
          );
        })}
      </TableBody>
    </Table>
  );
}
