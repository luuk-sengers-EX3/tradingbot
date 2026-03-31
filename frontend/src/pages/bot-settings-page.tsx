import { useState, useEffect, useRef } from 'react';
import { Play, Square, Trash2, Edit, Plus, FlaskConical, StopCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
  DialogFooter,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import { FieldLabel } from '@/components/shared/field-label';
import { PairCombobox } from '@/components/shared/pair-combobox';
import { BotActivityFeed } from '@/components/shared/bot-activity-feed';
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
import { StrategyGuide } from '@/components/shared/strategy-guide';
import { PositionSizeCalculator } from '@/components/shared/position-size-calculator';
import { cn } from '@/lib/utils';
import type { Bot, CreateBotRequest, StartTestRunRequest, TestRun } from '@/types/bot';

const DEFAULT_FORM: CreateBotRequest = {
  name: '',
  active_pair: 'XBT/USD',
  strategy: 'mean_reversion',
  max_position_size: 0.1,
  stop_loss_pct: 2,
  take_profit_pct: 4,
  max_daily_loss: 5,
  rsi_period: 14,
  rsi_oversold: 30,
  rsi_overbought: 70,
  bb_period: 20,
  bb_std: 2,
  volume_threshold: 1.5,
  fast_ema: 20,
  slow_ema: 50,
  adx_threshold: 25,
  candle_interval: 5,
  initial_equity: 10000,
  risk_per_trade: 1.0,
  paper_trading: true,
  market_type: 'spot',
};

function botToForm(bot: Bot): CreateBotRequest {
  return {
    name: bot.name,
    active_pair: bot.active_pair,
    strategy: bot.strategy,
    max_position_size: bot.max_position_size,
    stop_loss_pct: bot.stop_loss_pct,
    take_profit_pct: bot.take_profit_pct,
    max_daily_loss: bot.max_daily_loss,
    rsi_period: bot.rsi_period,
    rsi_oversold: bot.rsi_oversold,
    rsi_overbought: bot.rsi_overbought,
    bb_period: bot.bb_period,
    bb_std: bot.bb_std,
    volume_threshold: bot.volume_threshold,
    fast_ema: bot.fast_ema,
    slow_ema: bot.slow_ema,
    adx_threshold: bot.adx_threshold,
    candle_interval: bot.candle_interval,
    initial_equity: bot.initial_equity,
    risk_per_trade: bot.risk_per_trade ?? 1.0,
    paper_trading: bot.paper_trading,
    market_type: bot.market_type ?? 'spot',
  };
}

const STRATEGY_LABELS: Record<string, string> = {
  mean_reversion: 'Mean Reversion',
  rsi_reversal: 'RSI Reversal',
  trend_following: 'Trend Following',
  grid_trading: 'Grid Trading',
  momentum: 'Momentum',
  pairs_trading: 'Pairs Arb',
};

const MARKET_TYPE_LABELS: Record<string, string> = {
  spot: 'Spot',
  margin: 'Margin',
  futures: 'Futures',
};

function buildAutoName(pair: string, strategy: string, marketType: string): string {
  return `${pair} - ${STRATEGY_LABELS[strategy] ?? strategy} - ${MARKET_TYPE_LABELS[marketType] ?? marketType}`;
}

const INTERVALS = [
  { value: '1', label: '1 Minute' },
  { value: '5', label: '5 Minutes' },
  { value: '15', label: '15 Minutes' },
  { value: '60', label: '1 Hour' },
  { value: '240', label: '4 Hours' },
  { value: '1440', label: '1 Day' },
  { value: '10080', label: '1 Week' },
];

interface BotFormProps {
  form: CreateBotRequest;
  onChange: (field: keyof CreateBotRequest, value: unknown) => void;
}

function BotForm({ form, onChange }: BotFormProps) {
  const isMeanReversion = form.strategy === 'mean_reversion';
  const isRsiReversal = form.strategy === 'rsi_reversal';
  const isTrendFollowing = form.strategy === 'trend_following';
  const isGridTrading = form.strategy === 'grid_trading';
  const isMomentum = form.strategy === 'momentum';
  const isPairsTrading = form.strategy === 'pairs_trading';
  const usesRsi = isMeanReversion || isRsiReversal;
  const usesBB = isMeanReversion;

  return (
    <div className="space-y-4 py-2">
      {/* General */}
      <div className="grid grid-cols-2 gap-4">
        <div className="col-span-2 space-y-1">
          <FieldLabel label="Bot Name" helpText="Display name for this bot. Used in the sidebar and dashboard." htmlFor="name" />
          <Input id="name" value={form.name} onChange={(e) => onChange('name', e.target.value)} placeholder="My Bot" />
        </div>
        <div className="space-y-1">
          <FieldLabel label="Trading Pair" helpText="The pair this bot monitors (e.g., XBT/USD, ETH/USD). Must be available on Kraken." htmlFor="active_pair" />
          <PairCombobox value={form.active_pair} onChange={(v) => onChange('active_pair', v)} placeholder="Search pair..." />
        </div>
        <div className="space-y-1">
          <FieldLabel label="Strategy" helpText="Mean Reversion shorts overbought conditions. RSI Reversal shorts RSI peaks. Trend Following trades EMA crossovers in both directions." htmlFor="strategy" />
          <Select value={form.strategy} onValueChange={(v) => onChange('strategy', v)}>
            <SelectTrigger id="strategy"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="mean_reversion">Mean Reversion</SelectItem>
              <SelectItem value="rsi_reversal">RSI Reversal</SelectItem>
              <SelectItem value="trend_following">Trend Following</SelectItem>
              <SelectItem value="grid_trading">Grid Trading</SelectItem>
              <SelectItem value="momentum">Momentum</SelectItem>
              <SelectItem value="pairs_trading">Pairs / Stat Arb</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div className="col-span-2">
          <StrategyGuide strategy={form.strategy} />
        </div>
        <div className="space-y-1">
          <FieldLabel label="Timeframe" helpText="Candle interval for indicator calculations. Shorter = more signals but more noise. Longer = smoother but slower." htmlFor="candle_interval" />
          <Select value={String(form.candle_interval)} onValueChange={(v) => onChange('candle_interval', parseInt(v, 10))}>
            <SelectTrigger id="candle_interval"><SelectValue /></SelectTrigger>
            <SelectContent>
              {INTERVALS.map((i) => (
                <SelectItem key={i.value} value={i.value}>{i.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-1">
          <FieldLabel label="Initial Equity" helpText="Starting virtual balance in USD. Used for position sizing and performance tracking." htmlFor="initial_equity" />
          <Input id="initial_equity" type="number" value={form.initial_equity} onChange={(e) => onChange('initial_equity', parseFloat(e.target.value))} />
        </div>
      </div>

      {/* Risk Profile Presets */}
      <div className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Risk Profile</p>
        <div className="flex gap-2">
          {[
            { label: 'Conservative', risk: 0.5, stop: 1.5, maxPos: 0.05, dailyLoss: 2 },
            { label: 'Moderate', risk: 1.0, stop: 2.0, maxPos: 0.10, dailyLoss: 4 },
            { label: 'Aggressive', risk: 2.0, stop: 3.0, maxPos: 0.15, dailyLoss: 6 },
          ].map((preset) => {
            const isActive =
              form.risk_per_trade === preset.risk &&
              form.stop_loss_pct === preset.stop &&
              form.max_position_size === preset.maxPos &&
              form.max_daily_loss === preset.dailyLoss;
            return (
              <button
                key={preset.label}
                type="button"
                onClick={() => {
                  onChange('risk_per_trade', preset.risk);
                  onChange('stop_loss_pct', preset.stop);
                  onChange('max_position_size', preset.maxPos);
                  onChange('max_daily_loss', preset.dailyLoss);
                }}
                className={cn(
                  'rounded-2xl border px-3 py-1.5 text-xs font-semibold transition-colors',
                  isActive
                    ? 'border-[#00D4AA] bg-[#00D4AA]/10 text-[#00D4AA]'
                    : 'border-[#2D2D2D] text-[#777777] hover:border-[#00D4AA]/50 hover:text-[#AAAAAA]'
                )}
              >
                {preset.label}
              </button>
            );
          })}
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-1">
            <FieldLabel
              label="Risk Per Trade"
              helpText="How much of your account you are willing to lose if a trade hits its stop loss. At 1%, a $10,000 account risks $100 per trade — not $100 of position value, but $100 of potential loss."
              htmlFor="risk_per_trade"
            />
            <div className="relative">
              <Input
                id="risk_per_trade"
                type="number"
                step="0.1"
                min="0.1"
                max="5"
                value={form.risk_per_trade ?? 1.0}
                onChange={(e) => onChange('risk_per_trade', parseFloat(e.target.value))}
              />
              <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-[#777777]">%</span>
            </div>
          </div>
        </div>
      </div>

      {/* Risk */}
      <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Risk Parameters</p>
      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-1">
          <FieldLabel label="Max Position Size %" helpText="Maximum position size as % of equity. Limits exposure per trade." htmlFor="max_position_size" />
          <div className="relative">
            <Input id="max_position_size" type="number" step="1" min="1" max="100" value={form.max_position_size * 100} onChange={(e) => onChange('max_position_size', parseFloat(e.target.value) / 100)} />
            <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-[#777777]">%</span>
          </div>
        </div>
        <div className="space-y-1">
          <FieldLabel label="Stop Loss %" helpText="Fixed stop-loss percentage. When ATR stops are enabled, this serves as a fallback maximum." htmlFor="stop_loss_pct" />
          <div className="relative">
            <Input id="stop_loss_pct" type="number" step="0.1" value={form.stop_loss_pct} onChange={(e) => onChange('stop_loss_pct', parseFloat(e.target.value))} />
            <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-[#777777]">%</span>
          </div>
        </div>
        <div className="space-y-1">
          <FieldLabel label="Take Profit %" helpText="Take-profit target percentage. Position closes when profit reaches this level." htmlFor="take_profit_pct" />
          <div className="relative">
            <Input id="take_profit_pct" type="number" step="0.1" value={form.take_profit_pct} onChange={(e) => onChange('take_profit_pct', parseFloat(e.target.value))} />
            <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-[#777777]">%</span>
          </div>
        </div>
        <div className="space-y-1">
          <FieldLabel label="Max Daily Loss %" helpText="Daily loss limit as % of equity. Triggers the kill switch when exceeded." htmlFor="max_daily_loss" />
          <div className="relative">
            <Input id="max_daily_loss" type="number" step="0.5" value={form.max_daily_loss} onChange={(e) => onChange('max_daily_loss', parseFloat(e.target.value))} />
            <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-[#777777]">%</span>
          </div>
        </div>
      </div>

      <PositionSizeCalculator
        equity={form.initial_equity}
        riskPct={form.risk_per_trade ?? 1.0}
        stopLossPct={form.stop_loss_pct}
        takeProfitPct={form.take_profit_pct}
        maxPositionSize={form.max_position_size}
      />

      {/* Strategy-specific params */}
      <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
        {isTrendFollowing ? 'Trend Following Parameters' : usesRsi ? 'Strategy Parameters' : 'Strategy Parameters'}
      </p>

      <div className="grid grid-cols-2 gap-4">
        {/* RSI params — shown for mean_reversion and rsi_reversal */}
        {usesRsi && (
          <>
            <div className="space-y-1">
              <FieldLabel label="RSI Period" helpText="RSI lookback period. Lower (7-10) = more responsive. Higher (14-21) = smoother signals." htmlFor="rsi_period" />
              <Input id="rsi_period" type="number" value={form.rsi_period} onChange={(e) => onChange('rsi_period', parseInt(e.target.value, 10))} />
            </div>
            <div className="space-y-1">
              <FieldLabel label="RSI Overbought" helpText="RSI level considered overbought. Triggers short entry signals." htmlFor="rsi_overbought" />
              <Input id="rsi_overbought" type="number" value={form.rsi_overbought} onChange={(e) => onChange('rsi_overbought', parseInt(e.target.value, 10))} />
            </div>
            {isRsiReversal && (
              <div className="space-y-1">
                <FieldLabel label="RSI Oversold" helpText="RSI level considered oversold. Exit target for short positions." htmlFor="rsi_oversold" />
                <Input id="rsi_oversold" type="number" value={form.rsi_oversold} onChange={(e) => onChange('rsi_oversold', parseInt(e.target.value, 10))} />
              </div>
            )}
          </>
        )}

        {/* Bollinger Band params — only for mean_reversion */}
        {usesBB && (
          <>
            <div className="space-y-1">
              <FieldLabel label="BB Period" helpText="Bollinger Band lookback period. Controls band width sensitivity." htmlFor="bb_period" />
              <Input id="bb_period" type="number" value={form.bb_period} onChange={(e) => onChange('bb_period', parseInt(e.target.value, 10))} />
            </div>
            <div className="space-y-1">
              <FieldLabel label="BB Std Dev" helpText="Bollinger Band width multiplier. Higher = wider bands = fewer but stronger signals." htmlFor="bb_std" />
              <Input id="bb_std" type="number" step="0.1" value={form.bb_std} onChange={(e) => onChange('bb_std', parseFloat(e.target.value))} />
            </div>
            <div className="space-y-1">
              <FieldLabel label="Volume Threshold" helpText="Volume confirmation multiplier. Entry requires volume > this × average (1.5 = 50% above avg)." htmlFor="volume_threshold" />
              <Input id="volume_threshold" type="number" step="0.1" value={form.volume_threshold} onChange={(e) => onChange('volume_threshold', parseFloat(e.target.value))} />
            </div>
          </>
        )}

        {/* Grid / Momentum / Pairs info */}
        {isGridTrading && (
          <p className="col-span-2 text-xs text-[#777777]">
            Grid Trading places buy and sell levels around a moving average, profiting from range-bound oscillation.
            Grid spacing adapts to volatility via ATR. Best in sideways markets.
          </p>
        )}
        {isMomentum && (
          <p className="col-span-2 text-xs text-[#777777]">
            Momentum trades in the direction of recent returns over a lookback window.
            Uses volatility-scaled signals with ATR trailing stops. Strongest academic evidence of any strategy.
          </p>
        )}
        {isPairsTrading && (
          <p className="col-span-2 text-xs text-[#777777]">
            Statistical Arbitrage uses z-score mean reversion with Ornstein-Uhlenbeck half-life estimation.
            Trades when price deviates {'>'} 2σ from rolling mean and the series shows mean-reverting behavior.
          </p>
        )}

        {/* Trend following params — only for trend_following */}
        {isTrendFollowing && (
          <>
            <div className="space-y-1">
              <FieldLabel label="Fast EMA Period" helpText="Short-term EMA for crossover signals. Default 20. Lower = more sensitive." htmlFor="fast_ema" />
              <Input id="fast_ema" type="number" value={form.fast_ema} onChange={(e) => onChange('fast_ema', parseInt(e.target.value, 10))} />
            </div>
            <div className="space-y-1">
              <FieldLabel label="Slow EMA Period" helpText="Long-term EMA for crossover signals. Default 50. The trend direction." htmlFor="slow_ema" />
              <Input id="slow_ema" type="number" value={form.slow_ema} onChange={(e) => onChange('slow_ema', parseInt(e.target.value, 10))} />
            </div>
            <div className="space-y-1">
              <FieldLabel label="ADX Threshold" helpText="Minimum ADX for trend confirmation. 25 = moderate trend. Higher = only strong trends." htmlFor="adx_threshold" />
              <Input id="adx_threshold" type="number" step="1" value={form.adx_threshold} onChange={(e) => onChange('adx_threshold', parseFloat(e.target.value))} />
            </div>
          </>
        )}
      </div>

      <div className="flex items-center gap-3 pt-1">
        <Switch id="paper_trading" checked={form.paper_trading} onCheckedChange={(v) => onChange('paper_trading', v)} />
        <FieldLabel label="Paper Trading" helpText="Paper mode — bot runs with real market data but trades only on paper, no real orders." htmlFor="paper_trading" />
      </div>

      <div className="space-y-1">
        <FieldLabel
          label="Market Type"
          helpText="Spot: standard buy/sell. Margin: leveraged spot trading. Futures: perpetual contracts on Kraken Futures (requires Futures API keys)."
          htmlFor="market-type"
        />
        <Select
          value={form.market_type ?? 'spot'}
          onValueChange={(v) => onChange('market_type', v)}
        >
          <SelectTrigger id="market-type">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="spot">Spot</SelectItem>
            <SelectItem value="margin">Margin (Leveraged Spot)</SelectItem>
            <SelectItem value="futures">Futures (Perpetuals)</SelectItem>
          </SelectContent>
        </Select>
      </div>
    </div>
  );
}

const DEFAULT_TEST_RUN: StartTestRunRequest = {
  initial_equity: 10000,
  fee_rate: 0.0026,
  slippage_rate: 0.0005,
  use_atr_stops: true,
  atr_multiplier: 2.0,
  use_trend_filter: true,
  use_regime_detection: false,
  allow_longs: false,
  risk_per_trade: 0.01,
};

interface TestRunDialogProps {
  bot: Bot;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onStart: (botId: number, params: StartTestRunRequest) => Promise<void>;
}

function TestRunDialog({ bot, open, onOpenChange, onStart }: TestRunDialogProps) {
  const [params, setParams] = useState<StartTestRunRequest>({ ...DEFAULT_TEST_RUN });
  const [isStarting, setIsStarting] = useState(false);

  const set = (field: keyof StartTestRunRequest, value: unknown) =>
    setParams((prev) => ({ ...prev, [field]: value }));

  const handleStart = async () => {
    setIsStarting(true);
    try {
      await onStart(bot.id, params);
      onOpenChange(false);
    } finally {
      setIsStarting(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] max-w-lg overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Start Test Run — {bot.name}</DialogTitle>
        </DialogHeader>
        <div className="space-y-4 py-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Portfolio
          </p>
          <div className="grid grid-cols-3 gap-4">
            <div className="space-y-1">
              <FieldLabel label="Initial Equity" helpText="Starting virtual balance in USD." />
              <Input type="number" value={params.initial_equity} onChange={(e) => set('initial_equity', parseFloat(e.target.value))} />
            </div>
            <div className="space-y-1">
              <FieldLabel label="Fee Rate" helpText="Exchange fee per trade (0.0026 = 0.26%)." />
              <Input type="number" step="0.0001" value={params.fee_rate} onChange={(e) => set('fee_rate', parseFloat(e.target.value))} />
            </div>
            <div className="space-y-1">
              <FieldLabel label="Slippage Rate" helpText="Simulated slippage per trade (0.0005 = 0.05%)." />
              <Input type="number" step="0.0001" value={params.slippage_rate} onChange={(e) => set('slippage_rate', parseFloat(e.target.value))} />
            </div>
          </div>

          <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Strategy
          </p>
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1">
              <FieldLabel label="Strategy" helpText="Override the bot's default strategy for this test run." />
              <Select value={params.strategy ?? bot.strategy} onValueChange={(v) => set('strategy', v)}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="mean_reversion">Mean Reversion</SelectItem>
                  <SelectItem value="rsi_reversal">RSI Reversal</SelectItem>
                  <SelectItem value="trend_following">Trend Following</SelectItem>
                  <SelectItem value="grid_trading">Grid Trading</SelectItem>
                  <SelectItem value="momentum">Momentum</SelectItem>
                  <SelectItem value="pairs_trading">Pairs / Stat Arb</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="col-span-2">
              <StrategyGuide strategy={params.strategy ?? bot.strategy} />
            </div>
            <div className="space-y-1">
              <FieldLabel label="Risk Per Trade" helpText="Fraction of equity risked per trade (0.01 = 1%). Controls position sizing." />
              <Input type="number" step="0.005" value={params.risk_per_trade} onChange={(e) => set('risk_per_trade', parseFloat(e.target.value))} />
            </div>
          </div>

          <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Improvements
          </p>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <FieldLabel label="ATR Dynamic Stops" helpText="Dynamic stops based on market volatility instead of fixed percentage." />
              <Switch checked={params.use_atr_stops} onCheckedChange={(v) => set('use_atr_stops', v)} />
            </div>
            {params.use_atr_stops && (
              <div className="ml-4 w-32 space-y-1">
                <FieldLabel label="ATR Multiplier" helpText="ATR multiplier for stop distance. Higher = wider stops." />
                <Input type="number" step="0.5" value={params.atr_multiplier} onChange={(e) => set('atr_multiplier', parseFloat(e.target.value))} />
              </div>
            )}
            <div className="flex items-center justify-between">
              <FieldLabel label="Trend Filter (200-SMA)" helpText="200-SMA filter prevents short entries in uptrends." />
              <Switch checked={params.use_trend_filter} onCheckedChange={(v) => set('use_trend_filter', v)} />
            </div>
            <div className="flex items-center justify-between">
              <FieldLabel label="Auto Regime Detection" helpText="Auto-switch between mean reversion and trend following based on market volatility." />
              <Switch checked={params.use_regime_detection} onCheckedChange={(v) => set('use_regime_detection', v)} />
            </div>
            <div className="flex items-center justify-between">
              <FieldLabel label="Allow Long Entries" helpText="Enable long (buy) entries. Required for full trend following." />
              <Switch checked={params.allow_longs} onCheckedChange={(v) => set('allow_longs', v)} />
            </div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button
            className="rounded-2xl bg-[#FF6B35] hover:bg-[#FF6B35]/90 text-[#0D0D0D]"
            onClick={() => void handleStart()}
            disabled={isStarting}
          >
            <FlaskConical className="mr-2 h-4 w-4" />
            {isStarting ? 'Starting...' : 'Start Test Run'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export function BotSettingsPage() {
  const { bots, isLoading, error, fetchBots, createBot, updateBot, deleteBot, startBot, stopBot, startTestRun, stopTestRun, fetchTestRuns } =
    useBots();
  const { toast } = useToast();

  const [createOpen, setCreateOpen] = useState(false);
  const [editBot, setEditBot] = useState<Bot | null>(null);
  const [form, setForm] = useState<CreateBotRequest>({ ...DEFAULT_FORM });
  const [isSaving, setIsSaving] = useState(false);
  // Tracks whether the name field is still auto-generated (create mode only)
  const nameIsAuto = useRef(false);
  const [actionLoading, setActionLoading] = useState<number | null>(null);
  const [testRunBot, setTestRunBot] = useState<Bot | null>(null);
  const [activeTestRuns, setActiveTestRuns] = useState<Record<number, TestRun>>({});

  useEffect(() => {
    void fetchBots();
  }, [fetchBots]);

  // Load active test runs for each bot
  useEffect(() => {
    bots.forEach((bot) => {
      void fetchTestRuns(bot.id).then((runs) => {
        const active = runs.find((r) => r.status === 'running');
        if (active) {
          setActiveTestRuns((prev) => ({ ...prev, [bot.id]: active }));
        }
      }).catch(() => {});
    });
  }, [bots, fetchTestRuns]);

  const handleFormChange = (field: keyof CreateBotRequest, value: unknown) => {
    setForm((prev) => {
      const next = { ...prev, [field]: value };
      // Auto-update name while it hasn't been manually edited
      if (nameIsAuto.current && field !== 'name') {
        const pair = field === 'active_pair' ? (value as string) : prev.active_pair;
        const strategy = field === 'strategy' ? (value as string) : prev.strategy;
        const marketType = field === 'market_type' ? (value as string) : (prev.market_type ?? 'spot');
        next.name = buildAutoName(pair, strategy, marketType);
      }
      // User typed in the name field — stop auto-generating
      if (field === 'name') {
        nameIsAuto.current = false;
      }
      return next;
    });
  };

  const handleOpenCreate = () => {
    nameIsAuto.current = true;
    const initial = { ...DEFAULT_FORM };
    initial.name = buildAutoName(initial.active_pair, initial.strategy, initial.market_type ?? 'spot');
    setForm(initial);
    setCreateOpen(true);
  };

  const handleOpenEdit = (bot: Bot) => {
    nameIsAuto.current = false;
    setEditBot(bot);
    setForm(botToForm(bot));
  };

  const handleCreate = async () => {
    if (!form.name.trim()) {
      toast({ title: 'Validation Error', description: 'Bot name is required.', variant: 'destructive' });
      return;
    }
    try {
      setIsSaving(true);
      await createBot(form);
      setCreateOpen(false);
      toast({ title: 'Success', description: `Bot "${form.name}" created.` });
    } catch (err) {
      toast({
        title: 'Error',
        description: err instanceof Error ? err.message : 'Failed to create bot.',
        variant: 'destructive',
      });
    } finally {
      setIsSaving(false);
    }
  };

  const handleUpdate = async () => {
    if (!editBot) return;
    if (!form.name.trim()) {
      toast({ title: 'Validation Error', description: 'Bot name is required.', variant: 'destructive' });
      return;
    }
    try {
      setIsSaving(true);
      await updateBot(editBot.id, form);
      setEditBot(null);
      toast({ title: 'Success', description: `Bot "${form.name}" updated.` });
    } catch (err) {
      toast({
        title: 'Error',
        description: err instanceof Error ? err.message : 'Failed to update bot.',
        variant: 'destructive',
      });
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async (bot: Bot) => {
    if (!confirm(`Delete bot "${bot.name}"? This cannot be undone.`)) return;
    try {
      setActionLoading(bot.id);
      await deleteBot(bot.id);
      toast({ title: 'Deleted', description: `Bot "${bot.name}" deleted.` });
    } catch (err) {
      toast({
        title: 'Error',
        description: err instanceof Error ? err.message : 'Failed to delete bot.',
        variant: 'destructive',
      });
    } finally {
      setActionLoading(null);
    }
  };

  const handleStartTestRun = async (botId: number, params: StartTestRunRequest) => {
    try {
      const run = await startTestRun(botId, params);
      setActiveTestRuns((prev) => ({ ...prev, [botId]: run }));
      toast({ title: 'Test Run Started', description: `Test run #${run.id} is now active.` });
    } catch (err) {
      toast({
        title: 'Error',
        description: err instanceof Error ? err.message : 'Failed to start test run.',
        variant: 'destructive',
      });
      throw err;
    }
  };

  const handleStopTestRun = async (bot: Bot) => {
    const run = activeTestRuns[bot.id];
    if (!run) return;
    try {
      setActionLoading(bot.id);
      const stopped = await stopTestRun(bot.id, run.id);
      setActiveTestRuns((prev) => {
        const next = { ...prev };
        delete next[bot.id];
        return next;
      });
      toast({
        title: 'Test Run Stopped',
        description: `Run #${stopped.id}: ${stopped.total_trades} trades, P&L: $${stopped.total_pnl.toFixed(2)}`,
      });
    } catch (err) {
      toast({
        title: 'Error',
        description: err instanceof Error ? err.message : 'Failed to stop test run.',
        variant: 'destructive',
      });
    } finally {
      setActionLoading(null);
    }
  };

  const handleToggle = async (bot: Bot) => {
    try {
      setActionLoading(bot.id);
      if (bot.is_active) {
        await stopBot(bot.id);
        toast({ title: 'Stopped', description: `Bot "${bot.name}" stopped.` });
      } else {
        await startBot(bot.id);
        toast({ title: 'Started', description: `Bot "${bot.name}" started.` });
      }
    } catch (err) {
      toast({
        title: 'Error',
        description: err instanceof Error ? err.message : 'Action failed.',
        variant: 'destructive',
      });
    } finally {
      setActionLoading(null);
    }
  };

  if (isLoading) return <LoadingSkeleton variant="card" count={3} />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display text-2xl font-bold uppercase">BOTS</h2>
          <p className="text-sm text-muted-foreground">Manage your trading bots</p>
        </div>

        <Dialog open={createOpen} onOpenChange={setCreateOpen}>
          <DialogTrigger asChild>
            <Button className="rounded-2xl bg-[#00D4AA] hover:bg-[#00D4AA]/90 text-[#0D0D0D]" onClick={handleOpenCreate}>
              <Plus className="mr-2 h-4 w-4" />
              Create Bot
            </Button>
          </DialogTrigger>
          <DialogContent className="max-h-[90vh] max-w-lg overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Create New Bot</DialogTitle>
            </DialogHeader>
            <BotForm form={form} onChange={handleFormChange} />
            <DialogFooter>
              <Button variant="outline" onClick={() => setCreateOpen(false)}>
                Cancel
              </Button>
              <Button className="rounded-2xl bg-[#00D4AA] hover:bg-[#00D4AA]/90 text-[#0D0D0D]" onClick={() => void handleCreate()} disabled={isSaving}>
                {isSaving ? 'Creating...' : 'Create Bot'}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      {bots.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center text-muted-foreground">
            No bots yet. Create one to get started.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {bots.map((bot) => (
            <Card key={bot.id}>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <CardTitle className="text-base">{bot.name}</CardTitle>
                    <Badge
                      className={bot.is_active
                        ? 'rounded-2xl bg-[#00D4AA] text-[#0D0D0D] border-0'
                        : 'rounded-2xl bg-[#3D3D3D] text-[#777777] border-0'}
                    >
                      {bot.is_active ? 'Active' : 'Inactive'}
                    </Badge>
                    {bot.paper_trading && (
                      <Badge className="rounded-2xl bg-[#3D3D3D] text-[#777777] border-0">Paper</Badge>
                    )}
                    {activeTestRuns[bot.id] && (
                      <Badge className="rounded-2xl bg-[#FF6B35] text-[#0D0D0D] border-0 animate-pulse">
                        Test Run #{activeTestRuns[bot.id].id}
                      </Badge>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      className={bot.is_active
                        ? 'rounded-2xl bg-[#FF4444] hover:bg-[#FF4444]/90 text-white border-0'
                        : 'rounded-2xl bg-[#00D4AA] hover:bg-[#00D4AA]/90 text-[#0D0D0D] border-0'}
                      onClick={() => void handleToggle(bot)}
                      disabled={actionLoading === bot.id}
                    >
                      {bot.is_active ? (
                        <>
                          <Square className="mr-1 h-3 w-3" />
                          Stop
                        </>
                      ) : (
                        <>
                          <Play className="mr-1 h-3 w-3" />
                          Start
                        </>
                      )}
                    </Button>

                    {activeTestRuns[bot.id] ? (
                      <Button
                        size="sm"
                        className="rounded-2xl bg-[#3D2020] hover:bg-[#3D2020]/80 text-[#FF6B35] border-0"
                        onClick={() => void handleStopTestRun(bot)}
                        disabled={actionLoading === bot.id}
                      >
                        <StopCircle className="mr-1 h-3 w-3" />
                        Stop Test
                      </Button>
                    ) : (
                      <Button
                        size="sm"
                        className="rounded-2xl bg-[#FF6B35] hover:bg-[#FF6B35]/90 text-[#0D0D0D] border-0"
                        onClick={() => setTestRunBot(bot)}
                      >
                        <FlaskConical className="mr-1 h-3 w-3" />
                        Test Run
                      </Button>
                    )}

                    <Dialog
                      open={editBot?.id === bot.id}
                      onOpenChange={(open) => {
                        if (!open) setEditBot(null);
                      }}
                    >
                      <DialogTrigger asChild>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleOpenEdit(bot)}
                        >
                          <Edit className="h-3 w-3" />
                        </Button>
                      </DialogTrigger>
                      <DialogContent className="max-h-[90vh] max-w-lg overflow-y-auto">
                        <DialogHeader>
                          <DialogTitle>Edit Bot</DialogTitle>
                        </DialogHeader>
                        <BotForm form={form} onChange={handleFormChange} />
                        <DialogFooter>
                          <Button variant="outline" onClick={() => setEditBot(null)}>
                            Cancel
                          </Button>
                          <Button className="rounded-2xl bg-[#00D4AA] hover:bg-[#00D4AA]/90 text-[#0D0D0D]" onClick={() => void handleUpdate()} disabled={isSaving}>
                            {isSaving ? 'Saving...' : 'Save Changes'}
                          </Button>
                        </DialogFooter>
                      </DialogContent>
                    </Dialog>

                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => void handleDelete(bot)}
                      disabled={actionLoading === bot.id}
                      className="text-destructive hover:text-destructive"
                    >
                      <Trash2 className="h-3 w-3" />
                    </Button>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 gap-x-8 gap-y-1 text-sm sm:grid-cols-4">
                  <div>
                    <span className="text-muted-foreground">Pair</span>
                    <p className="font-medium">{bot.active_pair}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Strategy</span>
                    <p className="font-medium capitalize">{bot.strategy.replace('_', ' ')}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Stop Loss</span>
                    <p className="font-medium">{bot.stop_loss_pct}%</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Take Profit</span>
                    <p className="font-medium">{bot.take_profit_pct}%</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Max Position</span>
                    <p className="font-medium">{(bot.max_position_size * 100).toFixed(0)}%</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Max Daily Loss</span>
                    <p className="font-medium">{bot.max_daily_loss}%</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Initial Equity</span>
                    <p className="font-medium">${bot.initial_equity.toLocaleString()}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">RSI Period</span>
                    <p className="font-medium">{bot.rsi_period}</p>
                  </div>
                </div>

                {(bot.is_active || activeTestRuns[bot.id]) && (
                  <BotActivityFeed botId={bot.id} isActive={true} />
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {testRunBot && (
        <TestRunDialog
          bot={testRunBot}
          open={true}
          onOpenChange={(open) => { if (!open) setTestRunBot(null); }}
          onStart={handleStartTestRun}
        />
      )}
    </div>
  );
}
