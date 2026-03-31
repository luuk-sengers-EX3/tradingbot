import { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';

interface StrategyGuideProps {
  strategy: string;
}

interface GuideContent {
  name: string;
  description: string;
  keyParams: Array<{ label: string; value: string }>;
  bestFor: string;
  avoid: string;
  beginnerTip: string;
}

const GUIDES: Record<string, GuideContent> = {
  mean_reversion: {
    name: 'Mean Reversion',
    description: 'Shorts when price is overbought above Bollinger Bands with RSI confirmation.',
    keyParams: [
      { label: 'BB Period', value: '20 — lookback window for band calculation' },
      { label: 'BB Std Dev', value: '2.0 — band width; higher = fewer but stronger signals' },
      { label: 'RSI Period', value: '14 — smoothing period for RSI' },
      { label: 'RSI Overbought', value: '70 — minimum RSI to trigger entry' },
      { label: 'Volume Threshold', value: '1.5 — entry requires volume 50% above average' },
    ],
    bestFor: 'Sideways / ranging markets with clear support and resistance.',
    avoid: 'Strong trending markets — use the trend filter to mitigate false signals.',
    beginnerTip: 'Start with defaults, enable ATR stops and trend filter.',
  },
  rsi_reversal: {
    name: 'RSI Reversal',
    description: 'Shorts when RSI peaks above overbought and starts declining.',
    keyParams: [
      { label: 'RSI Period', value: '14 — lookback period for RSI calculation' },
      { label: 'RSI Overbought', value: '70 — level that triggers a short signal' },
      { label: 'RSI Oversold', value: '30 — exit target for short positions' },
    ],
    bestFor: 'Quick mean-reversion trades when RSI is at an extreme.',
    avoid: 'Markets with sustained momentum where RSI stays overbought for long periods.',
    beginnerTip: 'Keep RSI overbought at 70+ for fewer but higher-quality signals.',
  },
  trend_following: {
    name: 'Trend Following',
    description: 'Trades in the direction of EMA crossovers confirmed by ADX trend strength.',
    keyParams: [
      { label: 'Fast EMA', value: '20 — short-term trend line' },
      { label: 'Slow EMA', value: '50 — long-term trend line; crossover triggers signal' },
      { label: 'ADX Threshold', value: '25 — minimum trend strength required to enter' },
    ],
    bestFor: 'Strong trending markets with clear directional moves.',
    avoid: 'Choppy sideways markets — the ADX filter helps screen these out.',
    beginnerTip: 'Enable allow_longs for full trend capture. Higher ADX threshold = fewer trades but stronger trends.',
  },
  grid_trading: {
    name: 'Grid Trading',
    description: 'Places virtual buy/sell levels around a moving average, profits from oscillation.',
    keyParams: [
      { label: 'Grid Levels', value: '5 — number of price levels above/below MA' },
      { label: 'ATR Multiplier', value: '0.5 — controls grid spacing relative to volatility' },
      { label: 'MA Period', value: '50 — centre line for grid placement' },
    ],
    bestFor: 'Range-bound markets with regular oscillation.',
    avoid: 'Breakout or trending markets where the grid gets blown through.',
    beginnerTip: 'Combine with regime detection to auto-disable in trending markets.',
  },
  momentum: {
    name: 'Momentum',
    description: 'Trades in the direction of recent price momentum over a lookback window.',
    keyParams: [
      { label: 'Lookback Period', value: '20 — window used to measure momentum' },
      { label: 'Signal Threshold', value: '0.02 (2%) — minimum return to trigger a signal' },
    ],
    bestFor: 'Markets showing sustained directional moves.',
    avoid: 'Mean-reverting or choppy markets.',
    beginnerTip: 'The 2% threshold filters out noise. Higher = fewer trades. Works best with allow_longs enabled.',
  },
  pairs_trading: {
    name: 'Pairs / Stat Arb',
    description: 'Statistical arbitrage: trades when price deviates significantly from its rolling mean.',
    keyParams: [
      { label: 'Lookback Period', value: '60 — window for rolling mean and z-score' },
      { label: 'Entry Z-Score', value: '2.0 — standard deviations from mean to enter' },
      { label: 'Exit Z-Score', value: '0.5 — z-score at which to exit the trade' },
    ],
    bestFor: 'Markets that tend to revert to the mean (stationary prices).',
    avoid: 'Markets in sustained trends or with structural breaks.',
    beginnerTip: 'The strategy checks half-life of mean reversion — it won\'t enter if the math says the market isn\'t mean-reverting.',
  },
};

export function StrategyGuide({ strategy }: StrategyGuideProps) {
  const [expanded, setExpanded] = useState(false);
  const guide = GUIDES[strategy];

  if (!guide) return null;

  return (
    <div className="bg-[#1A1A1A] rounded-2xl p-4 text-xs text-[#777777]">
      <button
        type="button"
        className="flex w-full items-center justify-between"
        onClick={() => setExpanded((prev) => !prev)}
      >
        <span className="text-[#FF6B35] font-semibold">{guide.name} — Strategy Guide</span>
        {expanded ? (
          <ChevronUp className="h-3.5 w-3.5 text-[#777777]" />
        ) : (
          <ChevronDown className="h-3.5 w-3.5 text-[#777777]" />
        )}
      </button>

      {expanded && (
        <div className="mt-3 space-y-3">
          <p>{guide.description}</p>

          <div>
            <p className="mb-1 font-semibold text-[#AAAAAA]">Key Parameters</p>
            <ul className="space-y-1">
              {guide.keyParams.map((param) => (
                <li key={param.label}>
                  <span className="text-[#FF6B35]">{param.label}:</span>{' '}
                  {param.value}
                </li>
              ))}
            </ul>
          </div>

          <div>
            <p className="mb-0.5 font-semibold text-[#00D4AA]">Best for</p>
            <p>{guide.bestFor}</p>
          </div>

          <div>
            <p className="mb-0.5 font-semibold text-[#FF4444]">Avoid when</p>
            <p>{guide.avoid}</p>
          </div>

          <div>
            <p className="mb-0.5 font-semibold text-[#AAAAAA]">Beginner tip</p>
            <p>{guide.beginnerTip}</p>
          </div>
        </div>
      )}
    </div>
  );
}
