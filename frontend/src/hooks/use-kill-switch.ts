import { useCallback, useEffect, useState } from 'react';
import { useWebSocket } from '@/hooks/use-websocket';
import { WsMessageType } from '@/types/ws';
import type { KillSwitchPayload } from '@/types/ws';

interface KillSwitchState {
  triggered: boolean;
  reason: string;
  dismiss: () => void;
}

export function useKillSwitch(): KillSwitchState {
  const [state, setState] = useState({ triggered: false, reason: '' });
  const { subscribe } = useWebSocket();

  useEffect(() => {
    return subscribe(WsMessageType.KILL_SWITCH, (data) => {
      const payload = data as KillSwitchPayload;
      setState({ triggered: true, reason: payload.reason });
    });
  }, [subscribe]);

  const dismiss = useCallback(() => setState({ triggered: false, reason: '' }), []);

  return { ...state, dismiss };
}
