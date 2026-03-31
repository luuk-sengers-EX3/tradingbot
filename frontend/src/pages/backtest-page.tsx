import { useState, useEffect } from 'react';
import { BarChart2, TrendingUp, TrendingDown, ChevronDown, ChevronUp } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { useBots } from '@/hooks/use-bots';
import { useToast } from '@/hooks/use-toast';
import { LoadingSkeleton } from '@/components/shared/loading-skeleton';
import { ErrorBanner } from '@/components/shared/error-banner';
import { FieldLabel } from '@/components/shared/field-label';

import type { BacktestResult } from '@/types/bot';
import { formatTimestamp } from '@/lib/utils';

const INTERVALS = [
  { value: '15', label: '15 minutes' },
  { value: '60', label: '1 hour' },
  { value: '240', label: '4 hours' },
  { value: '1440', label: '1 day' },
];

const STRATEGY_PARAMS: Record<string, Array<{ key: string; label: string; helpText: string }>> = {
  rsi_reversal: [
    { key: 'rsi_period', label: 'RSI Period', helpText: 'Number of candles used to calculate RSI. Default: 14.' },
    { key: 'rsi_oversold', label: 'RSI Oversold', helpText: 'RSI level below which the market is considered oversold (buy signal).' },
    { key: 'rsi_overbought', label: 'RSI Overbought', helpText: 'RSI level above which the market is considered overbought (sell signal).' },
    { key: 'stop_loss_pct', label: 'Stop Loss %', helpText: 'Percentage drop from entry that triggers a stop-loss exit.' },
  ],
  mean_reversion: [
    { key: 'bb_period', label: 'BB Period', helpText: 'Bollinger Band period (number of candles for the moving average).' },
    { key: 'bb_std', label: 'BB Std Dev', helpText: 'Number of standard deviations for the Bollinger Band width.' },
    { key: 'volume_threshold', label: 'Volume Threshold', helpText: 'Minimum volume ratio required to confirm signals.' },
    { key: 'stop_loss_pct', label: 'Stop Loss %', helpText: 'Percentage drop from entry that triggers a stop-loss exit.' },
  ],
  trend_following: [
    { key: 'fast_ema', label: 'Fast EMA', helpText: 'Period for the fast exponential moving average.' },
    { key: 'slow_ema', label: 'Slow EMA', helpText: 'Period for the slow exponential moving average.' },
    { key: 'adx_threshold', label: 'ADX Threshold', helpText: 'Minimum ADX value to confirm a trend is present.' },
    { key: 'stop_loss_pct', label: 'Stop Loss %', helpText: 'Percentage drop from entry that triggers a stop-loss exit.' },
  ],
  momentum: [
    { key: 'fast_ema', label: 'Fast EMA', helpText: 'Period for the fast exponential moving average.' },
    { key: 'slow_ema', label: 'Slow EMA', helpText: 'Period for the slow exponential moving average.' },
    { key: 'rsi_period', label: 'RSI Period', helpText: 'Number of candles used to calculate RSI.' },
    { key: 'stop_loss_pct', label: 'Stop Loss %', helpText: 'Percentage drop from entry that triggers a stop-loss exit.' },
  ],
  grid_trading: [
    { key: 'bb_period', label: 'Grid Period', helpText: 'Period used to calculate price range for grid levels.' },
    { key: 'bb_std', label: 'Grid Std Dev', helpText: 'Width multiplier for the grid range.' },
    { key: 'stop_loss_pct', label: 'Stop Loss %', helpText: 'Percentage drop from entry that triggers a stop-loss exit.' },
  ],
  pairs_trading: [
    { key: 'stop_loss_pct', label: 'Stop Loss %', helpText: 'Percentage drop from entry that triggers a stop-loss exit.' },
  ],
};

function toDateInput(daysAgo: number): string {
  const d = new Date();
  d.setDate(d.getDate() - daysAgo);
  return d.toISOString().slice(0, 10);
}

function HowItWorksCard() {
  const [open, setOpen] = useState(false);

  return (
    <div className="bg-[#1A1A1A] rounded-2xl p-4">
      <button
        type="button"
        className="flex w-full items-center justify-between"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
      >
        <span className="text-[#FF6B35] font-display uppercase text-sm font-semibold">
          How does this work?
        </span>
        {open ? (
          <ChevronUp className="h-4 w-4 text-[#777777]" />
        ) : (
          <ChevronDown className="h-4 w-4 text-[#777777]" />
        )}
      </button>

      {open && (
        <div className="mt-3 space-y-3 text-xs text-[#777777] leading-relaxed">
          <p className="font-semibold text-[#FF6B35] font-display uppercase text-sm">
            HOW BACKTESTING WORKS
          </p>
          <p>
            Backtesting replays historical market data through your bot&apos;s strategy to simulate
            how it would have performed. Here&apos;s what happens:
          </p>
          <ol className="list-decimal list-inside space-y-1 pl-1">
            <li>Historical OHLCV candles are fetched from Kraken for your selected date range</li>
            <li>The bot&apos;s strategy evaluates each candle sequentially, just like live trading</li>
            <li>
              Paper trades are simulated with configurable fees (default 0.26%) and slippage (0.05%)
            </li>
            <li>
              Performance metrics are calculated: total trades, win rate, P&amp;L, max drawdown,
              Sharpe ratio
            </li>
          </ol>
          <p className="font-semibold text-[#AAAAAA]">Important notes:</p>
          <ul className="space-y-1 pl-1">
            <li>&#8226; Past performance does not predict future results</li>
            <li>&#8226; Backtests use the bot&apos;s current strategy configuration</li>
            <li>&#8226; Results include transaction costs for realistic performance estimation</li>
            <li>
              &#8226; The Sharpe ratio is annualized assuming 365 trading days (crypto markets)
            </li>
          </ul>
        </div>
      )}
    </div>
  );
}

interface StatCardProps {
  title: string;
  value: string;
  positive?: boolean | null;
  icon?: React.ReactNode;
}

function StatCard({ title, value, positive, icon }: StatCardProps) {
  return (
    <Card>
      <CardContent className="flex items-center gap-4 py-4">
        {icon && <div className="text-muted-foreground">{icon}</div>}
        <div>
          <p className="text-xs text-muted-foreground">{title}</p>
          <p
            className={
              positive === true
                ? 'text-lg font-bold text-[#00D4AA]'
                : positive === false
                  ? 'text-lg font-bold text-[#FF4444]'
                  : 'text-lg font-bold'
            }
          >
            {value}
          </p>
        </div>
      </CardContent>
    </Card>
  );
}

interface EquityCurvePreviewProps {
  curve: number[];
}

function EquityCurvePreview({ curve }: EquityCurvePreviewProps) {
  if (curve.length === 0) return null;
  const preview = [
    ...curve.slice(0, 5),
    ...(curve.length > 10 ? ['...'] : []),
    ...curve.slice(-5),
  ];

  return (
    <div className="space-y-2">
      <p className="text-sm font-medium">Equity Curve ({curve.length} points)</p>
      <div className="flex flex-wrap gap-1">
        {preview.map((val, i) =>
          val === '...' ? (
            <span key="ellipsis" className="self-end text-xs text-muted-foreground">
              ...
            </span>
          ) : (
            <span
              key={i}
              className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs"
            >
              ${(val as number).toFixed(0)}
            </span>
          ),
        )}
      </div>
    </div>
  );
}

function BacktestResultPanel({ result }: { result: BacktestResult }) {
  const pnlPositive = result.total_pnl >= 0;

  return (
    <div className="space-y-4">
      <h3 className="font-display text-base font-semibold uppercase">BACKTEST RESULTS</h3>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        <StatCard
          title="Total Trades"
          value={String(result.total_trades)}
          icon={<BarChart2 className="h-4 w-4" />}
        />
        <StatCard
          title="Win Rate"
          value={`${(result.win_rate * 100).toFixed(1)}%`}
          positive={result.win_rate >= 0.5}
        />
        <StatCard
          title="Total P&L"
          value={`$${Math.abs(result.total_pnl).toFixed(2)}`}
          positive={pnlPositive}
          icon={pnlPositive ? <TrendingUp className="h-4 w-4" /> : <TrendingDown className="h-4 w-4" />}
        />
        <StatCard
          title="Max Drawdown"
          value={`${(result.max_drawdown * 100).toFixed(2)}%`}
          positive={false}
        />
        <StatCard
          title="Sharpe Ratio"
          value={result.sharpe_ratio.toFixed(2)}
          positive={result.sharpe_ratio >= 1}
        />
      </div>
      <Card>
        <CardContent className="pt-4">
          <EquityCurvePreview curve={result.equity_curve} />
        </CardContent>
      </Card>
    </div>
  );
}

export function BacktestPage() {
  const { bots, isLoading: botsLoading, error: botsError, fetchBots, runBacktest, fetchBacktests } =
    useBots();
  const { toast } = useToast();

  const [selectedBotId, setSelectedBotId] = useState<string>('');
  const [startDate, setStartDate] = useState(toDateInput(90));
  const [endDate, setEndDate] = useState(toDateInput(0));
  const [interval, setInterval_] = useState('60');
  const [feeRate, setFeeRate] = useState('0.0026');
  const [slippageRate, setSlippageRate] = useState('0.0005');
  const [strategyParams, setStrategyParams] = useState<Record<string, string>>({});
  const [isRunning, setIsRunning] = useState(false);
  const [result, setResult] = useState<BacktestResult | null>(null);
  const [history, setHistory] = useState<BacktestResult[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  useEffect(() => {
    void fetchBots();
  }, [fetchBots]);

  useEffect(() => {
    if (!selectedBotId) {
      setStrategyParams({});
      return;
    }
    const bot = bots.find((b) => String(b.id) === selectedBotId);
    if (!bot) return;
    const paramDefs = STRATEGY_PARAMS[bot.strategy] ?? [];
    const filled: Record<string, string> = {};
    for (const p of paramDefs) {
      filled[p.key] = String((bot as unknown as Record<string, unknown>)[p.key] ?? '');
    }
    setStrategyParams(filled);
  }, [selectedBotId, bots]);

  useEffect(() => {
    if (!selectedBotId) {
      setHistory([]);
      return;
    }
    setHistoryLoading(true);
    fetchBacktests(parseInt(selectedBotId, 10))
      .then(setHistory)
      .catch(() => setHistory([]))
      .finally(() => setHistoryLoading(false));
  }, [selectedBotId, fetchBacktests]);

  const handleRun = async () => {
    if (!selectedBotId) {
      toast({ title: 'Select a bot', description: 'Please select a bot first.', variant: 'destructive' });
      return;
    }
    if (!startDate || !endDate) {
      toast({ title: 'Date required', description: 'Please set start and end dates.', variant: 'destructive' });
      return;
    }
    const parsedFeeRate = parseFloat(feeRate);
    const parsedSlippageRate = parseFloat(slippageRate);
    if (isNaN(parsedFeeRate) || parsedFeeRate < 0) {
      toast({ title: 'Invalid fee rate', description: 'Fee rate must be a non-negative number.', variant: 'destructive' });
      return;
    }
    if (isNaN(parsedSlippageRate) || parsedSlippageRate < 0) {
      toast({ title: 'Invalid slippage rate', description: 'Slippage rate must be a non-negative number.', variant: 'destructive' });
      return;
    }
    const extraParams: Record<string, number> = {};
    for (const [k, v] of Object.entries(strategyParams)) {
      const n = parseFloat(v);
      if (!isNaN(n)) extraParams[k] = n;
    }
    try {
      setIsRunning(true);
      setResult(null);
      const res = await runBacktest(
        parseInt(selectedBotId, 10),
        startDate,
        endDate,
        parseInt(interval, 10),
        parsedFeeRate,
        parsedSlippageRate,
        extraParams,
      );
      setResult(res);
      setHistory((prev) => [res, ...prev]);
      toast({ title: 'Backtest complete', description: `${res.total_trades} trades analysed.` });
    } catch (err) {
      toast({
        title: 'Backtest failed',
        description: err instanceof Error ? err.message : 'Unknown error',
        variant: 'destructive',
      });
    } finally {
      setIsRunning(false);
    }
  };

  if (botsLoading) return <LoadingSkeleton variant="card" count={2} />;
  if (botsError) return <ErrorBanner message={botsError} />;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-2xl font-bold uppercase">BACKTEST</h2>
        <p className="text-sm text-muted-foreground">
          Run historical simulations to evaluate bot strategies
        </p>
      </div>

      <HowItWorksCard />

      <Card>
        <CardHeader>
          <CardTitle><h3 className="font-display text-base font-semibold uppercase">CONFIGURATION</h3></CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div className="space-y-1">
              <FieldLabel
                label="Bot"
                helpText="Select the bot whose current strategy configuration will be used for the backtest."
                htmlFor="bot-select"
              />
              <Select value={selectedBotId} onValueChange={setSelectedBotId}>
                <SelectTrigger id="bot-select">
                  <SelectValue placeholder="Select a bot..." />
                </SelectTrigger>
                <SelectContent>
                  {bots.map((bot) => (
                    <SelectItem key={bot.id} value={String(bot.id)}>
                      {bot.name} ({bot.active_pair})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1">
              <FieldLabel
                label="Start Date"
                helpText="The beginning of the historical date range to simulate."
                htmlFor="start-date"
              />
              <Input
                id="start-date"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
              />
            </div>

            <div className="space-y-1">
              <FieldLabel
                label="End Date"
                helpText="The end of the historical date range to simulate."
                htmlFor="end-date"
              />
              <Input
                id="end-date"
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
              />
            </div>

            <div className="space-y-1">
              <FieldLabel
                label="Candle Interval"
                helpText="The timeframe of each candle. Shorter intervals produce more trades but require more data."
                htmlFor="interval-select"
              />
              <Select value={interval} onValueChange={setInterval_}>
                <SelectTrigger id="interval-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {INTERVALS.map((iv) => (
                    <SelectItem key={iv.value} value={iv.value}>
                      {iv.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1">
              <FieldLabel
                label="Fee Rate"
                helpText="Proportional transaction fee applied on each trade leg. Kraken default is 0.26% (0.0026). Enter as a decimal, e.g. 0.0026."
                htmlFor="fee-rate"
              />
              <Input
                id="fee-rate"
                type="number"
                step="0.0001"
                min="0"
                value={feeRate}
                onChange={(e) => setFeeRate(e.target.value)}
                placeholder="0.0026"
              />
            </div>

            <div className="space-y-1">
              <FieldLabel
                label="Slippage Rate"
                helpText="Proportional slippage applied against the trader on each fill. Default is 0.05% (0.0005). Enter as a decimal, e.g. 0.0005."
                htmlFor="slippage-rate"
              />
              <Input
                id="slippage-rate"
                type="number"
                step="0.0001"
                min="0"
                value={slippageRate}
                onChange={(e) => setSlippageRate(e.target.value)}
                placeholder="0.0005"
              />
            </div>
          </div>

          {selectedBotId && (() => {
            const bot = bots.find((b) => String(b.id) === selectedBotId);
            const paramDefs = bot ? (STRATEGY_PARAMS[bot.strategy] ?? []) : [];
            if (paramDefs.length === 0) return null;
            return (
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#777777]">
                  // strategy_params — {bot?.strategy?.replace(/_/g, ' ')}
                </p>
                <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
                  {paramDefs.map((p) => (
                    <div key={p.key} className="space-y-1">
                      <FieldLabel label={p.label} helpText={p.helpText} htmlFor={`sp-${p.key}`} />
                      <Input
                        id={`sp-${p.key}`}
                        type="number"
                        value={strategyParams[p.key] ?? ''}
                        onChange={(e) =>
                          setStrategyParams((prev) => ({ ...prev, [p.key]: e.target.value }))
                        }
                      />
                    </div>
                  ))}
                </div>
              </div>
            );
          })()}

          <Button className="rounded-2xl bg-[#FF6B35] hover:bg-[#FF6B35]/90 text-white" onClick={() => void handleRun()} disabled={isRunning || !selectedBotId}>
            {isRunning ? 'Running...' : 'Run Backtest'}
          </Button>
        </CardContent>
      </Card>

      {isRunning && <LoadingSkeleton variant="card" count={1} />}

      {result && !isRunning && <BacktestResultPanel result={result} />}

      {history.length > 0 && (
        <div className="space-y-3">
          <h3 className="font-display text-base font-semibold uppercase">PREVIOUS BACKTESTS</h3>
          {historyLoading ? (
            <LoadingSkeleton variant="card" count={2} />
          ) : (
            <div className="space-y-2">
              {history.map((h) => (
                <Card
                  key={h.id}
                  className="cursor-pointer hover:bg-accent/30 transition-colors"
                  onClick={() => setResult(h)}
                >
                  <CardContent className="flex items-center justify-between py-3">
                    <div className="flex items-center gap-4 text-sm">
                      <span className="font-medium">{h.pair}</span>
                      <span className="text-muted-foreground capitalize">{h.strategy.replace('_', ' ')}</span>
                      <span className="text-muted-foreground">{formatTimestamp(h.started_at)}</span>
                    </div>
                    <div className="flex items-center gap-4 text-sm">
                      <span>{h.total_trades} trades</span>
                      <span>{(h.win_rate * 100).toFixed(1)}% win</span>
                      <span className={h.total_pnl >= 0 ? 'text-[#00D4AA]' : 'text-[#FF4444]'}>
                        {h.total_pnl >= 0 ? '+' : '-'}${Math.abs(h.total_pnl).toFixed(2)}
                      </span>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
