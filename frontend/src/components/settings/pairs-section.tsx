import { Input } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import { FieldLabel } from '@/components/shared/field-label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { CANDLE_INTERVALS } from '@/lib/constants';
import type { SettingsResponse, SettingsUpdate } from '@/types/settings';

interface PairsSectionProps {
  settings: SettingsResponse;
  dirtyFields: SettingsUpdate;
  onFieldChange: (field: keyof SettingsUpdate, value: string | boolean | number) => void;
}

export function PairsSection({ settings, dirtyFields, onFieldChange }: PairsSectionProps) {
  const activePairs = (dirtyFields.active_pairs as string | undefined) ?? settings.active_pairs;
  const aiEnabled = (dirtyFields.ai_reasoning_enabled as boolean | undefined) ?? settings.ai_reasoning_enabled;
  const paperTrading = settings.paper_trading;
  const candleInterval = (dirtyFields.candle_interval as number | undefined) ?? settings.candle_interval;

  return (
    <div className="space-y-4">
      <h3 className="font-display text-lg font-semibold uppercase">TRADING CONFIGURATION</h3>

      <div className="space-y-2">
        <FieldLabel label="Active Pairs" helpText="Comma-separated list of trading pairs to monitor (e.g., XBT/USD,ETH/USD)." htmlFor="active_pairs" />
        <Input
          id="active_pairs"
          value={activePairs}
          onChange={(e) => onFieldChange('active_pairs', e.target.value)}
          placeholder="XBT/USD, ETH/USD, SOL/USD"
        />
      </div>

      <div className="space-y-2">
        <FieldLabel label="Candle Interval" helpText="Candle timeframe in minutes. Shorter = more signals but more noise." htmlFor="candle_interval" />
        <Select
          value={String(candleInterval)}
          onValueChange={(v) => onFieldChange('candle_interval', Number(v))}
        >
          <SelectTrigger className="w-40">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {CANDLE_INTERVALS.map((i) => (
              <SelectItem key={i} value={String(i)}>
                {i >= 60 ? `${i / 60}h` : `${i}m`}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="flex items-center justify-between">
        <FieldLabel label="AI Reasoning" helpText="Enable AI-powered analysis of trade signals using Claude. Adds reasoning text to decisions." htmlFor="ai_reasoning" />
        <Switch
          id="ai_reasoning"
          checked={aiEnabled}
          onCheckedChange={(checked) => onFieldChange('ai_reasoning_enabled', checked)}
        />
      </div>

      <div className="flex items-center justify-between">
        <FieldLabel label="Paper Trading" helpText="Global paper trading mode. When enabled, no real orders are sent to Kraken." htmlFor="live_trading" />
        <TooltipProvider>
          <Tooltip>
            <TooltipTrigger asChild>
              <div>
                <Switch
                  id="live_trading"
                  checked={!paperTrading}
                  disabled={paperTrading}
                />
              </div>
            </TooltipTrigger>
            {paperTrading && (
              <TooltipContent>
                <p>Set PAPER_TRADING=false in .env to enable live trading</p>
              </TooltipContent>
            )}
          </Tooltip>
        </TooltipProvider>
      </div>
    </div>
  );
}
