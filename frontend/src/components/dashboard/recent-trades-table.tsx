import { useTrades } from '@/hooks/use-trades';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { EmptyState } from '@/components/shared/empty-state';
import { LoadingSkeleton } from '@/components/shared/loading-skeleton';
import { ErrorBanner } from '@/components/shared/error-banner';
import { formatCurrency, formatPercentage, formatPnl, formatTimestamp, cn } from '@/lib/utils';
import { History } from 'lucide-react';

export function RecentTradesTable() {
  const { data, isLoading, error } = useTrades({ status: 'closed', per_page: 10 });

  if (error) return <ErrorBanner message={error} />;
  if (isLoading) return <LoadingSkeleton variant="table-row" count={3} />;

  const realTrades = data ? data.items.filter((t) => !t.paper) : [];

  if (!data || realTrades.length === 0) {
    return <EmptyState icon={History} title="No completed trades yet" description="Trades will appear here once positions are closed." />;
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Date</TableHead>
          <TableHead>Pair</TableHead>
          <TableHead>Strategy</TableHead>
          <TableHead>Direction</TableHead>
          <TableHead className="text-right">Entry</TableHead>
          <TableHead className="text-right">Exit</TableHead>
          <TableHead className="text-right">SL</TableHead>
          <TableHead className="text-right">TP</TableHead>
          <TableHead className="text-right">P&amp;L</TableHead>
          <TableHead className="text-right">P&amp;L %</TableHead>
          <TableHead>Closed At</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {realTrades.map((t) => (
          <TableRow key={t.id}>
            <TableCell>{formatTimestamp(t.opened_at)}</TableCell>
            <TableCell className="font-medium">{t.pair}</TableCell>
            <TableCell>{t.strategy}</TableCell>
            <TableCell>
              <span className={cn('rounded px-1.5 py-0.5 text-[10px] font-bold uppercase', t.direction === 'long' ? 'bg-[#00D4AA]/20 text-[#00D4AA]' : 'bg-[#FF4444]/20 text-[#FF4444]')}>
                {t.direction === 'long' ? 'LONG' : 'SHORT'}
              </span>
            </TableCell>
            <TableCell className="text-right">{formatCurrency(t.entry_price)}</TableCell>
            <TableCell className="text-right">
              {t.exit_price != null ? formatCurrency(t.exit_price) : '\u2014'}
            </TableCell>
            <TableCell className="text-right text-[#FF4444]">
              {t.stop_loss_price != null ? formatCurrency(t.stop_loss_price) : '\u2014'}
            </TableCell>
            <TableCell className="text-right text-[#00D4AA]">
              {t.take_profit_price != null ? formatCurrency(t.take_profit_price) : '\u2014'}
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
                t.pnl_percentage != null && t.pnl_percentage > 0
                  ? 'text-[#00D4AA]'
                  : t.pnl_percentage != null && t.pnl_percentage < 0
                    ? 'text-[#FF4444]'
                    : '',
              )}
            >
              {t.pnl_percentage != null ? formatPercentage(t.pnl_percentage) : '\u2014'}
            </TableCell>
            <TableCell>{t.closed_at ? formatTimestamp(t.closed_at) : '\u2014'}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
