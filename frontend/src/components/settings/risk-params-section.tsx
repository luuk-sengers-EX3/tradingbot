import { Input } from '@/components/ui/input';
import { FieldLabel } from '@/components/shared/field-label';
import type { SettingsResponse, SettingsUpdate } from '@/types/settings';

interface RiskParamsSectionProps {
  settings: SettingsResponse;
  dirtyFields: SettingsUpdate;
  onFieldChange: (field: keyof SettingsUpdate, value: number) => void;
  errors: Record<string, string>;
}

const RISK_FIELDS: Array<{
  key: keyof SettingsUpdate;
  label: string;
  helpText: string;
  min?: number;
  max?: number;
  step?: number;
  isPct?: boolean;
}> = [
  { key: 'max_position_pct', label: 'Max Position %', helpText: 'Maximum position size as percentage of total equity. Limits exposure per trade.', min: 0.01, max: 100, step: 0.5, isPct: true },
  { key: 'max_open_positions', label: 'Max Open Positions', helpText: 'Maximum number of simultaneous open positions across all pairs.', min: 1, step: 1 },
  { key: 'stop_loss_pct', label: 'Stop Loss %', helpText: 'Default stop-loss percentage. Overridden by bot-specific settings.', min: 0.01, step: 0.5, isPct: true },
  { key: 'max_daily_loss_pct', label: 'Max Daily Loss %', helpText: 'Daily loss limit percentage. Triggers kill switch when cumulative daily losses exceed this.', min: 0.01, step: 0.5, isPct: true },
  { key: 'cooldown_minutes', label: 'Cooldown (Minutes)', helpText: 'Minimum wait time (minutes) between trades on the same pair. Prevents overtrading.', min: 0, step: 1 },
  { key: 'refresh_rate_ms', label: 'Refresh Rate (ms)', helpText: 'Polling interval for market data and dashboard updates, in milliseconds. Minimum 500ms. Higher values reduce API rate limit issues.', min: 500, step: 100 },
];

export function RiskParamsSection({ settings, dirtyFields, onFieldChange, errors }: RiskParamsSectionProps) {
  return (
    <div className="space-y-4">
      <h3 className="font-display text-lg font-semibold uppercase">RISK PARAMETERS</h3>
      <div className="grid grid-cols-2 gap-4">
        {RISK_FIELDS.map(({ key, label, helpText, min, max, step, isPct }) => (
          <div key={key} className="space-y-2">
            <FieldLabel label={label} helpText={helpText} htmlFor={key} />
            <div className={isPct ? 'relative' : undefined}>
              <Input
                id={key}
                type="number"
                min={min}
                max={max}
                step={step}
                value={(dirtyFields[key] as number | undefined) ?? (settings[key as keyof SettingsResponse] as number) ?? ''}
                onChange={(e) => onFieldChange(key, Number(e.target.value))}
              />
              {isPct && (
                <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-[#777777]">%</span>
              )}
            </div>
            {errors[key] && <p className="text-xs text-[#FF4444]">{errors[key]}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}
