export interface BotStatus {
  active: boolean;
  uptime_seconds: number | null;
  active_pairs: string[];
  paper_trading: boolean;
  open_positions: number;
}

export interface Bot {
  id: number;
  name: string;
  active_pair: string;
  strategy: string;
  max_position_size: number;
  stop_loss_pct: number;
  take_profit_pct: number;
  max_daily_loss: number;
  rsi_period: number;
  rsi_oversold: number;
  rsi_overbought: number;
  bb_period: number;
  bb_std: number;
  volume_threshold: number;
  fast_ema: number;
  slow_ema: number;
  adx_threshold: number;
  candle_interval: number;
  initial_equity: number;
  risk_per_trade: number;
  paper_trading: boolean;
  market_type: string;
  is_active: boolean;
}

export interface CreateBotRequest {
  name: string;
  active_pair: string;
  strategy: string;
  max_position_size: number;
  stop_loss_pct: number;
  take_profit_pct: number;
  max_daily_loss: number;
  rsi_period: number;
  rsi_oversold: number;
  rsi_overbought: number;
  bb_period: number;
  bb_std: number;
  volume_threshold: number;
  fast_ema: number;
  slow_ema: number;
  adx_threshold: number;
  candle_interval: number;
  initial_equity: number;
  risk_per_trade: number;
  paper_trading: boolean;
  market_type: string;
}

export type UpdateBotRequest = Partial<CreateBotRequest>;

export interface TestRun {
  id: number;
  bot_id: number;
  status: string;
  started_at: string;
  ended_at: string | null;
  initial_equity: number;
  current_equity: number;
  peak_equity: number;
  total_trades: number;
  winning_trades: number;
  total_pnl: number;
  total_fees: number;
  max_drawdown: number;
  fee_rate: number;
  slippage_rate: number;
  win_rate: number;
}

export interface StartTestRunRequest {
  initial_equity?: number;
  fee_rate?: number;
  slippage_rate?: number;
  strategy?: string;
  use_atr_stops?: boolean;
  atr_multiplier?: number;
  use_trend_filter?: boolean;
  use_regime_detection?: boolean;
  allow_longs?: boolean;
  risk_per_trade?: number;
  bb_period?: number;
  bb_std?: number;
  rsi_period?: number;
  rsi_overbought?: number;
  volume_threshold?: number;
  fast_ema?: number;
  slow_ema?: number;
  adx_threshold?: number;
  stop_loss_pct?: number;
  max_position_size?: number;
}

export interface BacktestResult {
  id: number;
  bot_id: number;
  pair: string;
  strategy: string;
  total_trades: number;
  win_rate: number;
  total_pnl: number;
  max_drawdown: number;
  sharpe_ratio: number;
  equity_curve: number[];
  started_at: string;
  ended_at: string;
}
