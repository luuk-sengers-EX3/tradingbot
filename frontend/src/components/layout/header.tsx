import { useState } from 'react';
import { useLocation } from 'react-router-dom';
import { Loader2, Play, Square, ShieldAlert } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { useBotStatus } from '@/hooks/use-bot-status';
import { formatUptime } from '@/lib/utils';
import { StatusIndicator } from '@/components/shared/status-indicator';
import { ConfirmDialog } from '@/components/shared/confirm-dialog';
import { useToast } from '@/hooks/use-toast';

const PAGE_TITLES: Record<string, string> = {
  '/': 'Dashboard',
  '/reasoning': 'Trade Reasoning',
  '/market': 'Market Feed',
  '/settings': 'Settings',
};

export function Header() {
  const location = useLocation();
  const { botStatus, startBot, stopBot, emergencyStopBot } = useBotStatus();
  const { toast } = useToast();
  const [isActing, setIsActing] = useState(false);
  const [confirmAction, setConfirmAction] = useState<'stop' | 'emergency' | null>(null);

  const title = PAGE_TITLES[location.pathname] ?? 'Dashboard';
  const isActive = botStatus?.active ?? false;

  const handleAction = async (action: () => Promise<void>, successMsg: string) => {
    try {
      setIsActing(true);
      await action();
      toast({ title: 'Success', description: successMsg });
    } catch {
      toast({ title: 'Error', description: 'Action failed. Check the logs.', variant: 'destructive' });
    } finally {
      setIsActing(false);
      setConfirmAction(null);
    }
  };

  return (
    <>
      <header className="flex h-14 items-center justify-between px-6">
        <div className="flex items-center gap-4">
          <h2 className="font-display text-3xl font-bold uppercase">{title}</h2>
          <StatusIndicator status={isActive ? 'running' : 'stopped'} />
          {botStatus?.uptime_seconds != null && (
            <span className="text-sm text-[#00D4AA]">
              // running {formatUptime(botStatus.uptime_seconds)}
            </span>
          )}
          {botStatus?.paper_trading && (
            <Badge className="bg-[#FF6B35] text-[#0D0D0D] font-semibold rounded-full">PAPER</Badge>
          )}
        </div>

        <div className="flex items-center gap-2">
          {!isActive && (
            <Button
              size="sm"
              className="bg-[#00D4AA] text-[#0D0D0D] hover:bg-[#00D4AA]/90 rounded-full"
              disabled={isActing}
              onClick={() => void handleAction(startBot, 'Bot started successfully.')}
            >
              {isActing ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <Play className="mr-1 h-4 w-4" />}
              Start
            </Button>
          )}
          {isActive && (
            <>
              <Button
                size="sm"
                className="bg-[#3D3D3D] text-[#777777] hover:bg-[#3D3D3D]/80 rounded-full border-0"
                disabled={isActing}
                onClick={() => setConfirmAction('stop')}
              >
                <Square className="mr-1 h-4 w-4" />
                Stop
              </Button>
              <Button
                size="sm"
                className="bg-[#3D2020] text-[#FF4444] hover:bg-[#3D2020]/80 rounded-full border-0"
                disabled={isActing}
                onClick={() => setConfirmAction('emergency')}
              >
                <ShieldAlert className="mr-1 h-4 w-4" />
                [EMERGENCY STOP]
              </Button>
            </>
          )}
        </div>
      </header>

      <ConfirmDialog
        open={confirmAction === 'stop'}
        title="Stop Bot"
        description="Are you sure you want to stop the bot? Open positions will remain until manually closed."
        confirmLabel="Stop Bot"
        variant="default"
        onConfirm={() => void handleAction(stopBot, 'Bot stopped successfully.')}
        onCancel={() => setConfirmAction(null)}
      />

      <ConfirmDialog
        open={confirmAction === 'emergency'}
        title="Emergency Stop"
        description="This will immediately stop the bot and attempt to close all open positions. This action cannot be undone."
        confirmLabel="Emergency Stop"
        variant="destructive"
        onConfirm={() => void handleAction(emergencyStopBot, 'Emergency stop executed.')}
        onCancel={() => setConfirmAction(null)}
      />
    </>
  );
}
