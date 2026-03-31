import { useWebSocket } from '@/hooks/use-websocket';
import { Loader2 } from 'lucide-react';

export function ConnectionBanner() {
  const { status } = useWebSocket();

  if (status === 'connected' || status === 'connecting') return null;

  const isReconnecting = status === 'reconnecting';

  return (
    <div className="flex items-center justify-center gap-2 bg-[#FF6B35]/20 px-4 py-2 text-sm text-[#FF6B35]">
      {isReconnecting && <Loader2 className="h-4 w-4 animate-spin" />}
      <span>
        {isReconnecting
          ? 'Live updates paused \u2014 reconnecting...'
          : 'Disconnected from server. Attempting to reconnect...'}
      </span>
    </div>
  );
}
