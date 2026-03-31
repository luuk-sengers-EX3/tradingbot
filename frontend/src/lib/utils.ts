import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

export function formatCurrency(n: number, currency: string = 'USD', decimals: number = 2): string {
  const symbol = currency === 'EUR' ? '€' : '$';
  const sign = n < 0 ? '-' : '';
  return `${sign}${symbol}${Math.abs(n).toFixed(decimals)}`;
}

export function formatPercentage(n: number, showSign = true): string {
  const prefix = showSign && n > 0 ? '+' : '';
  return `${prefix}${n.toFixed(2)}%`;
}

export function formatUptime(seconds: number): string {
  if (seconds < 60) return `${Math.floor(seconds)}s`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m`;
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  return m > 0 ? `${h}h ${m}m` : `${h}h`;
}

export function formatTimestamp(iso: string): string {
  const tz = typeof window !== 'undefined'
    ? localStorage.getItem('timezone') || Intl.DateTimeFormat().resolvedOptions().timeZone
    : 'UTC';

  const date = new Date(iso);
  if (isNaN(date.getTime())) {
    // Fallback: try replacing space with T for Python datetime strings
    const fixed = new Date(iso.replace(' ', 'T') + 'Z');
    if (isNaN(fixed.getTime())) return iso;
    return new Intl.DateTimeFormat('en-GB', {
      day: 'numeric', month: 'short', year: 'numeric',
      hour: '2-digit', minute: '2-digit', hour12: false,
      timeZone: tz,
    }).format(fixed);
  }
  return new Intl.DateTimeFormat('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit', hour12: false,
    timeZone: tz,
  }).format(date);
}

export function formatPrice(n: number, currency: string = 'USD', decimals?: number): string {
  if (decimals != null) return formatCurrency(n, currency, decimals);
  if (n >= 1 || n <= -1) return formatCurrency(n, currency);
  const symbol = currency === 'EUR' ? '€' : '$';
  const sign = n < 0 ? '-' : '';
  return `${sign}${symbol}${Math.abs(n).toFixed(6)}`;
}

export function formatQuantity(n: number, decimals: number = 4): string {
  return n.toFixed(decimals);
}

/** Format P&L with adaptive precision — avoids showing $0.00 for tiny non-zero amounts. */
export function formatPnl(n: number, currency: string = 'USD'): string {
  const abs = Math.abs(n);
  if (abs === 0) return formatCurrency(0, currency);
  // Use enough decimals so the value doesn't round to zero
  if (abs < 0.005) return formatCurrency(n, currency, 4);
  if (abs < 0.05) return formatCurrency(n, currency, 3);
  return formatCurrency(n, currency);
}
