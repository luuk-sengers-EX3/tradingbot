export interface TradeResponse {
  id: number;
  pair: string;
  strategy: string;
  entry_price: number;
  exit_price: number | null;
  quantity: number;
  paper: boolean;
  direction: string;
  opened_at: string;
  closed_at: string | null;
  pnl: number | null;
  status: string;
  /** Computed server-side: (pnl / (entry_price * quantity)) * 100 */
  pnl_percentage: number | null;
  stop_loss_price: number | null;
  take_profit_price: number | null;
}

export interface TradeListResponse {
  total: number;
  page: number;
  per_page: number;
  items: TradeResponse[];
}

export interface TradeFilters {
  status?: string;
  pair?: string;
  page?: number;
  per_page?: number;
}
