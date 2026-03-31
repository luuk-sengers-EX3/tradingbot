import { useEffect, useState } from 'react';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { apiGet } from '@/lib/api';
import type { DecisionFilters as DecisionFiltersType } from '@/types/decision';

interface DecisionFiltersProps {
  filters: DecisionFiltersType;
  onFilterChange: (filters: DecisionFiltersType) => void;
}

const STRATEGIES: { value: string; label: string }[] = [
  { value: 'mean_reversion', label: 'Mean Reversion' },
  { value: 'rsi_reversal', label: 'RSI Reversal' },
  { value: 'trend_following', label: 'Trend Following' },
  { value: 'grid_trading', label: 'Grid Trading' },
  { value: 'momentum', label: 'Momentum' },
  { value: 'pairs_trading', label: 'Pairs / Stat Arb' },
];

const ACTIONS: { value: string; label: string }[] = [
  { value: 'open_short', label: 'Open Short' },
  { value: 'close_short', label: 'Close Short' },
  { value: 'open_long', label: 'Open Long' },
  { value: 'close_long', label: 'Close Long' },
  { value: 'hold', label: 'Hold' },
  { value: 'rejected', label: 'Rejected' },
];

export function DecisionFilters({ filters, onFilterChange }: DecisionFiltersProps) {
  const [pairs, setPairs] = useState<string[]>([]);

  useEffect(() => {
    apiGet<string[]>('/api/market/pairs')
      .then((data) => setPairs(data))
      .catch(() => setPairs([]));
  }, []);

  const handleChange = (key: keyof DecisionFiltersType, value: string) => {
    const newValue = value === 'all' ? undefined : value;
    onFilterChange({ ...filters, [key]: newValue, page: 1 });
  };

  return (
    <div className="flex gap-3">
      <Select
        value={filters.strategy ?? 'all'}
        onValueChange={(v) => handleChange('strategy', v)}
      >
        <SelectTrigger className="w-44">
          <SelectValue placeholder="Strategy" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">All Strategies</SelectItem>
          {STRATEGIES.map((s) => (
            <SelectItem key={s.value} value={s.value}>
              {s.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Select value={filters.pair ?? 'all'} onValueChange={(v) => handleChange('pair', v)}>
        <SelectTrigger className="w-40">
          <SelectValue placeholder="Pair" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">All Pairs</SelectItem>
          {pairs.map((p) => (
            <SelectItem key={p} value={p}>
              {p}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Select value={filters.action ?? 'all'} onValueChange={(v) => handleChange('action', v)}>
        <SelectTrigger className="w-40">
          <SelectValue placeholder="Action" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">All Actions</SelectItem>
          {ACTIONS.map((a) => (
            <SelectItem key={a.value} value={a.value}>
              {a.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
