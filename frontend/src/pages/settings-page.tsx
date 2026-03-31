import { useState } from 'react';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { FieldLabel } from '@/components/shared/field-label';
import { useSettings } from '@/hooks/use-settings';
import { useToast } from '@/hooks/use-toast';
import { useCurrency } from '@/context/currency-context';
import { ErrorBanner } from '@/components/shared/error-banner';
import { LoadingSkeleton } from '@/components/shared/loading-skeleton';
import { ApiKeysSection } from '@/components/settings/api-keys-section';
import { RiskParamsSection } from '@/components/settings/risk-params-section';
import type { SettingsUpdate } from '@/types/settings';
import { setRefreshRate } from '@/lib/refresh-rate';

const COMMON_TIMEZONES = [
  'UTC',
  'Europe/London',
  'Europe/Amsterdam',
  'Europe/Berlin',
  'Europe/Paris',
  'America/New_York',
  'America/Chicago',
  'America/Denver',
  'America/Los_Angeles',
  'Asia/Tokyo',
  'Asia/Shanghai',
  'Asia/Singapore',
  'Asia/Dubai',
  'Australia/Sydney',
  'Pacific/Auckland',
];

export function SettingsPage() {
  const { data: settings, isLoading, error, saveSettings, testConnection } = useSettings();
  const { toast } = useToast();
  const { currency, setCurrency } = useCurrency();
  const [dirtyFields, setDirtyFields] = useState<SettingsUpdate>({});
  const [timezone, setTimezone] = useState<string>(
    () => localStorage.getItem('timezone') || Intl.DateTimeFormat().resolvedOptions().timeZone
  );
  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({});
  const [isSaving, setIsSaving] = useState(false);
  const [testLoading, setTestLoading] = useState(false);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);

  const handleFieldChange = (field: keyof SettingsUpdate, value: unknown) => {
    setDirtyFields((prev) => ({ ...prev, [field]: value }));
    setValidationErrors((prev) => {
      const next = { ...prev };
      delete next[field];
      return next;
    });
  };

  const validate = (): boolean => {
    const errors: Record<string, string> = {};
    if (dirtyFields.max_position_pct != null && (dirtyFields.max_position_pct <= 0 || dirtyFields.max_position_pct > 100)) {
      errors.max_position_pct = 'Must be between 0 (exclusive) and 100 (inclusive)';
    }
    if (dirtyFields.stop_loss_pct != null && dirtyFields.stop_loss_pct <= 0) {
      errors.stop_loss_pct = 'Must be greater than 0';
    }
    if (dirtyFields.max_open_positions != null && dirtyFields.max_open_positions < 1) {
      errors.max_open_positions = 'Must be at least 1';
    }
    if (dirtyFields.refresh_rate_ms != null && dirtyFields.refresh_rate_ms < 500) {
      errors.refresh_rate_ms = 'Must be at least 500ms';
    }
    setValidationErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSave = async () => {
    if (!validate()) return;
    try {
      setIsSaving(true);
      await saveSettings(dirtyFields);
      if (dirtyFields.refresh_rate_ms != null) {
        setRefreshRate(dirtyFields.refresh_rate_ms);
      }
      setDirtyFields({});
      toast({ title: 'Success', description: 'Settings saved successfully.' });
    } catch {
      toast({ title: 'Error', description: 'Failed to save settings.', variant: 'destructive' });
    } finally {
      setIsSaving(false);
    }
  };

  const handleTestConnection = async () => {
    try {
      setTestLoading(true);
      setTestResult(null);
      const result = await testConnection();
      setTestResult(result);
      toast({ title: 'Success', description: 'Connection test passed.' });
    } catch {
      setTestResult({ success: false, message: 'Connection test failed.' });
      toast({ title: 'Error', description: 'Connection test failed.', variant: 'destructive' });
    } finally {
      setTestLoading(false);
    }
  };

  if (isLoading) return <LoadingSkeleton variant="card" count={4} />;
  if (error) return <ErrorBanner message={error} />;
  if (!settings) return null;

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <ApiKeysSection
        settings={settings}
        dirtyFields={dirtyFields}
        onFieldChange={(field, value) => handleFieldChange(field, value)}
        onTestConnection={handleTestConnection}
        testLoading={testLoading}
        testResult={testResult}
      />

      <Separator />

      <RiskParamsSection
        settings={settings}
        dirtyFields={dirtyFields}
        onFieldChange={(field, value) => handleFieldChange(field, value)}
        errors={validationErrors}
      />

      <Card>
        <CardHeader>
          <CardTitle><h3 className="font-display text-base font-semibold uppercase">DISPLAY PREFERENCES</h3></CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-1">
            <FieldLabel label="Display Currency" helpText="Display currency for P&L values and equity. Choose between USD and EUR." htmlFor="currency-select" />
            <Select
              value={dirtyFields.preferred_currency ?? settings.preferred_currency ?? currency}
              onValueChange={(v) => {
                handleFieldChange('preferred_currency', v);
                setCurrency(v);
              }}
            >
              <SelectTrigger id="currency-select" className="w-40">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="USD">USD ($)</SelectItem>
                <SelectItem value="EUR">EUR (€)</SelectItem>
              </SelectContent>
            </Select>
            <p className="text-xs text-muted-foreground">
              P&amp;L and equity values will be shown in this currency.
            </p>
          </div>
          <div className="space-y-1">
            <FieldLabel label="Timezone" helpText="Timestamps throughout the app will be displayed in this timezone." htmlFor="timezone-select" />
            <Select
              value={timezone}
              onValueChange={(v) => {
                setTimezone(v);
                localStorage.setItem('timezone', v);
              }}
            >
              <SelectTrigger id="timezone-select" className="w-64">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {COMMON_TIMEZONES.map((tz) => (
                  <SelectItem key={tz} value={tz}>
                    {tz}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      <div className="sticky bottom-0 border-t border-border bg-background py-4">
        <Button className="rounded-2xl bg-[#00D4AA] hover:bg-[#00D4AA]/90 text-[#0D0D0D]" onClick={() => void handleSave()} disabled={isSaving || Object.keys(dirtyFields).length === 0}>
          {isSaving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
          Save Settings
        </Button>
      </div>
    </div>
  );
}
