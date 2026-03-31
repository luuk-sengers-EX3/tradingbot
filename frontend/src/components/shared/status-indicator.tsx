import { cn } from '@/lib/utils';

interface StatusIndicatorProps {
  status: 'running' | 'stopped' | 'error';
  label?: string;
}

export function StatusIndicator({ status, label }: StatusIndicatorProps) {
  const dotColour = {
    running: 'bg-[#00D4AA]',
    stopped: 'bg-[#FF4444]',
    error: 'bg-[#FF6B35]',
  }[status];

  return (
    <div className="flex items-center gap-2">
      <span
        className={cn(
          'inline-block h-2.5 w-2.5 rounded-full',
          dotColour,
          status === 'running' && 'animate-pulse',
        )}
      />
      {label && <span className="text-sm text-muted-foreground">{label}</span>}
    </div>
  );
}
