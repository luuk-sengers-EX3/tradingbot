export const WS_URL = 'ws://localhost:8000/ws/dashboard';

export const ACTION_COLOURS: Record<string, 'destructive' | 'default' | 'secondary' | 'outline'> = {
  open_short: 'destructive',
  close_short: 'default',
  hold: 'secondary',
  rejected: 'outline',
};

export const DEFAULT_PAIRS = ['XBT/USD', 'ETH/USD', 'SOL/USD', 'DOT/USD'];

export const CANDLE_INTERVALS = [1, 5, 15, 60, 240];
