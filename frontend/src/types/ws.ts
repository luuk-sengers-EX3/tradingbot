import type { BotStatus } from '@/types/bot';

export enum WsMessageType {
  POSITION_UPDATE = 'position_update',
  PNL_TICK = 'pnl_tick',
  KILL_SWITCH = 'kill_switch',
  BOT_STATUS = 'bot_status',
  DECISION_NEW = 'decision_new',
  ERROR = 'error',
}

export type WsConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'reconnecting';

export interface WsMessage {
  type: WsMessageType;
  data: unknown;
}

export interface PositionUpdatePayload {
  positions: Array<{
    pair: string;
    strategy: string;
    entry_price: number;
    current_price: number;
    unrealised_pnl: number;
    opened_at: string;
  }>;
}

export interface PnlTickPayload {
  realised: number;
  unrealised: number;
}

export interface KillSwitchPayload {
  triggered: true;
  reason: string;
}

export type BotStatusPayload = BotStatus;
