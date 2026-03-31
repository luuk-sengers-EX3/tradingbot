export interface DecisionResponse {
  id: number;
  timestamp: string;
  strategy: string;
  pair: string;
  action: string;
  confidence: number;
  indicators: Record<string, number>;
  reasoning: string;
  ai_analysis: string | null;
  trade_id: number | null;
}

export interface DecisionListResponse {
  total: number;
  page: number;
  per_page: number;
  items: DecisionResponse[];
}

export interface DecisionFilters {
  strategy?: string;
  pair?: string;
  action?: string;
  page?: number;
  per_page?: number;
}
