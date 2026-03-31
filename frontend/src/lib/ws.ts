import type { WsConnectionStatus, WsMessage } from '@/types/ws';

/** Framework-agnostic reconnecting WebSocket with exponential backoff. */
export class ReconnectingWebSocket {
  private _socket: WebSocket | null = null;
  private _retryCount = 0;
  private _retryTimeout: ReturnType<typeof setTimeout> | null = null;
  private _pingInterval: ReturnType<typeof setInterval> | null = null;
  private _closed = false;
  private readonly _maxDelay: number;

  onMessage: (msg: WsMessage) => void = () => {};
  onStatusChange: (status: WsConnectionStatus) => void = () => {};

  constructor(
    private readonly url: string,
    options?: { maxDelay?: number },
  ) {
    this._maxDelay = options?.maxDelay ?? 30000;
  }

  connect(): void {
    if (this._closed) return;
    this.onStatusChange('connecting');
    const socket = new WebSocket(this.url);
    this._socket = socket;

    socket.onopen = () => {
      this._retryCount = 0;
      if (this._retryTimeout) {
        clearTimeout(this._retryTimeout);
        this._retryTimeout = null;
      }
      this.onStatusChange('connected');
      this._pingInterval = setInterval(() => {
        if (socket.readyState === WebSocket.OPEN) socket.send('ping');
      }, 30000);
    };

    socket.onmessage = (event) => {
      if (event.data === 'pong' || event.data === 'ping') return;
      try {
        const msg = JSON.parse(event.data as string) as WsMessage;
        this.onMessage(msg);
      } catch {
        /* ignore non-JSON messages */
      }
    };

    socket.onclose = () => this._scheduleReconnect();
    socket.onerror = () => this._scheduleReconnect();
  }

  private _scheduleReconnect(): void {
    if (this._closed) return;
    if (this._pingInterval) {
      clearInterval(this._pingInterval);
      this._pingInterval = null;
    }
    this.onStatusChange('reconnecting');
    const delay = Math.min(1000 * Math.pow(2, this._retryCount), this._maxDelay);
    this._retryCount++;
    this._retryTimeout = setTimeout(() => this.connect(), delay);
  }

  close(): void {
    this._closed = true;
    if (this._pingInterval) clearInterval(this._pingInterval);
    if (this._retryTimeout) clearTimeout(this._retryTimeout);
    if (this._socket) {
      this._socket.onclose = null;
      this._socket.close(1000);
    }
    this.onStatusChange('disconnected');
  }
}
