export interface SettingsResponse {
  kraken_api_key: string;
  kraken_api_secret: string;
  anthropic_api_key: string;
  kraken_futures_api_key: string;
  kraken_futures_api_secret: string;
  max_position_pct: number;
  max_open_positions: number;
  stop_loss_pct: number;
  max_daily_loss_pct: number;
  cooldown_minutes: number;
  bb_period: number;
  bb_std_dev: number;
  rsi_period: number;
  rsi_overbought: number;
  rsi_neutral: number;
  volume_multiplier: number;
  /** Comma-separated string of trading pairs, e.g. "XBT/USD,ETH/USD" */
  active_pairs: string;
  paper_trading: boolean;
  ai_reasoning_enabled: boolean;
  candle_interval: number;
  preferred_currency: string;
  refresh_rate_ms: number;
}

/** All fields optional -- only send dirty fields in PUT request */
export interface SettingsUpdate {
  kraken_api_key?: string;
  kraken_api_secret?: string;
  anthropic_api_key?: string;
  kraken_futures_api_key?: string;
  kraken_futures_api_secret?: string;
  max_position_pct?: number;
  max_open_positions?: number;
  stop_loss_pct?: number;
  max_daily_loss_pct?: number;
  cooldown_minutes?: number;
  bb_period?: number;
  bb_std_dev?: number;
  rsi_period?: number;
  rsi_overbought?: number;
  rsi_neutral?: number;
  volume_multiplier?: number;
  /** Comma-separated string of trading pairs */
  active_pairs?: string;
  paper_trading?: boolean;
  ai_reasoning_enabled?: boolean;
  candle_interval?: number;
  preferred_currency?: string;
  refresh_rate_ms?: number;
}
