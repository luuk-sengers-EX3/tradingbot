import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { ReconnectingWebSocket } from '@/lib/ws';
import { WS_URL } from '@/lib/constants';
import type { WsConnectionStatus, WsMessage, WsMessageType } from '@/types/ws';

type Subscriber = (data: unknown) => void;

interface WebSocketContextValue {
  status: WsConnectionStatus;
  lastMessage: WsMessage | null;
  subscribe: (type: WsMessageType, callback: Subscriber) => () => void;
}

const WebSocketContext = createContext<WebSocketContextValue | null>(null);

export function WebSocketProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<WsConnectionStatus>('connecting');
  const [lastMessage, setLastMessage] = useState<WsMessage | null>(null);
  const subscribersRef = useRef<Map<string, Set<Subscriber>>>(new Map());
  const wsRef = useRef<ReconnectingWebSocket | null>(null);

  useEffect(() => {
    const ws = new ReconnectingWebSocket(WS_URL);
    wsRef.current = ws;
    ws.onStatusChange = setStatus;
    ws.onMessage = (msg) => {
      setLastMessage(msg);
      subscribersRef.current.get(msg.type)?.forEach((cb) => cb(msg.data));
    };
    ws.connect();
    return () => ws.close();
  }, []);

  const subscribe = useCallback((type: WsMessageType, callback: Subscriber) => {
    const key = type as string;
    if (!subscribersRef.current.has(key)) subscribersRef.current.set(key, new Set());
    subscribersRef.current.get(key)!.add(callback);
    return () => {
      subscribersRef.current.get(key)?.delete(callback);
    };
  }, []);

  return (
    <WebSocketContext.Provider value={{ status, lastMessage, subscribe }}>
      {children}
    </WebSocketContext.Provider>
  );
}

export function useWebSocketContext(): WebSocketContextValue {
  const ctx = useContext(WebSocketContext);
  if (!ctx) throw new Error('useWebSocketContext must be used within WebSocketProvider');
  return ctx;
}
