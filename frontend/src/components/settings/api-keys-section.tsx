import { useState } from 'react';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Eye, EyeOff, Loader2 } from 'lucide-react';
import { FieldLabel } from '@/components/shared/field-label';
import type { SettingsResponse, SettingsUpdate } from '@/types/settings';

interface ApiKeysSectionProps {
  settings: SettingsResponse;
  dirtyFields: SettingsUpdate;
  onFieldChange: (field: keyof SettingsUpdate, value: string) => void;
  onTestConnection: () => Promise<void>;
  testLoading: boolean;
  testResult: { success: boolean; message: string } | null;
}

export function ApiKeysSection({
  settings,
  dirtyFields,
  onFieldChange,
  onTestConnection,
  testLoading,
  testResult,
}: ApiKeysSectionProps) {
  const [showKeys, setShowKeys] = useState<Record<string, boolean>>({});

  const toggleVisibility = (field: string) => {
    setShowKeys((prev) => ({ ...prev, [field]: !prev[field] }));
  };

  const spotKeyFields = [
    { key: 'kraken_api_key' as const, label: 'Kraken API Key', helpText: 'Your Kraken API key. Required for live trading. Get it from Kraken → Security → API.' },
    { key: 'kraken_api_secret' as const, label: 'Kraken API Secret', helpText: 'Your Kraken API secret. Never shared — stored encrypted on the server.' },
    { key: 'anthropic_api_key' as const, label: 'Anthropic API Key', helpText: 'Anthropic API key for AI-powered trade reasoning analysis. Optional feature.' },
  ];

  const futuresKeyFields = [
    { key: 'kraken_futures_api_key' as const, label: 'Kraken Futures Public Key', helpText: 'Your Public Key from Kraken Futures (futures.kraken.com → Settings → API Keys). Required to trade perpetuals.' },
    { key: 'kraken_futures_api_secret' as const, label: 'Kraken Futures Private Key', helpText: 'Your Private Key from Kraken Futures. Stored encrypted on the server. Never grant Withdrawal permissions to this key.' },
  ];

  const renderKeyField = ({ key, label, helpText }: { key: keyof SettingsUpdate & keyof SettingsResponse; label: string; helpText: string }) => (
    <div key={key} className="space-y-2">
      <FieldLabel label={label} helpText={helpText} htmlFor={key} />
      <div className="relative">
        <Input
          id={key}
          type={showKeys[key] ? 'text' : 'password'}
          placeholder={settings[key] as string || 'Not set'}
          value={(dirtyFields[key] as string | undefined) ?? ''}
          onChange={(e) => onFieldChange(key, e.target.value)}
          className="pr-10"
        />
        <button
          type="button"
          onClick={() => toggleVisibility(key)}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground"
        >
          {showKeys[key] ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
        </button>
      </div>
    </div>
  );

  return (
    <div className="space-y-4">
      <h3 className="font-display text-lg font-semibold uppercase">API KEYS</h3>

      {/* Spot API Keys */}
      <div className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-wider text-[#777777]">// spot_api</p>
        {spotKeyFields.map(renderKeyField)}
      </div>

      {/* Futures API Keys */}
      <div className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-wider text-[#777777]">// futures_api</p>
        {futuresKeyFields.map(renderKeyField)}
      </div>

      <div className="flex items-center gap-3">
        <Button variant="outline" size="sm" className="rounded-2xl" onClick={() => void onTestConnection()} disabled={testLoading}>
          {testLoading && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}
          Test Connection
        </Button>
        {testResult && (
          <span className={testResult.success ? 'text-sm text-[#00D4AA]' : 'text-sm text-[#FF4444]'}>
            {testResult.message}
          </span>
        )}
      </div>
    </div>
  );
}
