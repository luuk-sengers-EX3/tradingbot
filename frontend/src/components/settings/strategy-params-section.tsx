import { Input } from '@/components/ui/input';
import { FieldLabel } from '@/components/shared/field-label';
import type { SettingsResponse, SettingsUpdate } from '@/types/settings';

interface StrategyParamsSectionProps {
  settings: SettingsResponse;
  dirtyFields: SettingsUpdate;
  onFieldChange: (field: keyof SettingsUpdate, value: number) => void;
  errors: Record<string, string>;
}

const STRATEGY_FIELDS: Array<{
  key: keyof SettingsUpdate;
  label: string;
  helpText: string;
  min?: number;
  step?: number;
}> = [
  { key: 'bb_period', label: 'Bollinger Band Period', helpText: 'Default Bollinger Band period for all bots.', min: 2, step: 1 },
  { key: 'bb_std_dev', label: 'BB Standard Deviation', helpText: 'Default Bollinger Band standard deviation.', min: 0.1, step: 0.1 },
  { key: 'rsi_period', label: 'RSI Period', helpText: 'Default RSI calculation period.', min: 2, step: 1 },
  { key: 'rsi_overbought', label: 'RSI Overbought', helpText: 'Default RSI overbought threshold.', min: 50, step: 1 },
  { key: 'rsi_neutral', label: 'RSI Neutral', helpText: 'RSI neutral level — exit target for RSI reversal strategy positions.', min: 1, step: 1 },
  { key: 'volume_multiplier', label: 'Volume Multiplier', helpText: 'Default volume confirmation multiplier.', min: 0.1, step: 0.1 },
];

export function StrategyParamsSection({
  settings,
  dirtyFields,
  onFieldChange,
  errors,
}: StrategyParamsSectionProps) {
  return (
    <div className="space-y-4">
      <h3 className="font-display text-lg font-semibold uppercase">STRATEGY PARAMETERS</h3>
      <div className="grid grid-cols-2 gap-4">
        {STRATEGY_FIELDS.map(({ key, label, helpText, min, step }) => (
          <div key={key} className="space-y-2">
            <FieldLabel label={label} helpText={helpText} htmlFor={key} />
            <Input
              id={key}
              type="number"
              min={min}
              step={step}
              value={(dirtyFields[key] as number | undefined) ?? (settings[key as keyof SettingsResponse] as number) ?? ''}
              onChange={(e) => onFieldChange(key, Number(e.target.value))}
            />
            {errors[key] && <p className="text-xs text-[#FF4444]">{errors[key]}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}
