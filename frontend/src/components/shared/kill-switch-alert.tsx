import { useKillSwitch } from '@/hooks/use-kill-switch';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { ShieldAlert, X } from 'lucide-react';

export function KillSwitchAlert() {
  const { triggered, reason, dismiss } = useKillSwitch();

  if (!triggered) return null;

  return (
    <Alert variant="destructive" className="mb-4 rounded-2xl border-0 bg-[#3D2020]">
      <ShieldAlert className="h-5 w-5 text-[#FF4444]" />
      <AlertTitle className="text-[#FF4444]">Kill switch triggered</AlertTitle>
      <AlertDescription className="flex items-center justify-between">
        <span>Bot stopped automatically. Reason: {reason}</span>
        <button onClick={dismiss} className="ml-4 shrink-0">
          <X className="h-4 w-4" />
        </button>
      </AlertDescription>
    </Alert>
  );
}
