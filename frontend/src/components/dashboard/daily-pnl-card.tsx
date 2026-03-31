import { usePnl } from '@/hooks/use-pnl';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { formatCurrency, cn } from '@/lib/utils';

export function DailyPnlCard() {
  const { pnl } = usePnl();

  const realised = pnl?.realised ?? 0;
  const unrealised = pnl?.unrealised ?? 0;
  const total = realised + unrealised;

  const colourFor = (n: number) =>
    n > 0 ? 'text-[#00D4AA]' : n < 0 ? 'text-[#FF4444]' : 'text-foreground';

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle><h3 className="font-display text-sm font-semibold uppercase text-muted-foreground">DAILY P&amp;L</h3></CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-sm text-muted-foreground">Realised</span>
          <span className={cn('text-sm font-medium', colourFor(realised))}>
            {formatCurrency(realised)}
          </span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-sm text-muted-foreground">Unrealised</span>
          <span className={cn('text-sm font-medium', colourFor(unrealised))}>
            {formatCurrency(unrealised)}
          </span>
        </div>
        <div className="border-t border-border pt-3">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium">Total</span>
            <span className={cn('text-lg font-bold', colourFor(total))}>
              {formatCurrency(total)}
            </span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
