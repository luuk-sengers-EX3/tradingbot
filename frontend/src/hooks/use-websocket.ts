import { useWebSocketContext } from '@/context/websocket-context';

export function useWebSocket() {
  return useWebSocketContext();
}
