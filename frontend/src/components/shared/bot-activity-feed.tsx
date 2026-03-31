import { useCallback, useEffect, useState } from 'react';
import { Activity, TrendingDown, TrendingUp, Minus, ShieldAlert } from 'lucide-react';
import { apiGet } from '@/lib/api';


interface Decision {
  id: number;
  timestamp: string;
  strategy: string;
  pair: string;
  action: string;
  confidence: number;
  reasoning: string;
}

interface DecisionList {
  total: number;
  page: number;
  per_page: number;
  items: Decision[];
}

interface BotActivityFeedProps {
  botId: number;
  isActive: boolean;
}

const ACTION_CONFIG: Record<string, { icon: typeof Activity; color: string; label: string }> = {
  open_short: { icon: TrendingDown, color: '#FF4444', label: 'SHORT' },
  close_short: { icon: TrendingUp, color: '#00D4AA', label: 'CLOSE' },
  open_long: { icon: TrendingUp, color: '#00D4AA', label: 'LONG' },
  close_long: { icon: TrendingDown, color: '#FF6B35', label: 'CLOSE' },
  hold: { icon: Minus, color: '#777777', label: 'HOLD' },
  rejected: { icon: ShieldAlert, color: '#FF6B35', label: 'REJECTED' },
};

function formatTime(ts: string): string {
  const d = new Date(ts);
  return d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

export function BotActivityFeed({ botId, isActive }: BotActivityFeedProps) {
  const [decisions, setDecisions] = useState<Decision[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchDecisions = useCallback(async () => {
    try {
      const data = await apiGet<DecisionList>('/decisions', {
        bot_id: botId,
        per_page: 20,
        page: 1,
      });
      setDecisions(data.items);
    } catch {
      // Silently fail — feed is non-critical
    } finally {
      setLoading(false);
    }
  }, [botId]);

  useEffect(() => {
    void fetchDecisions();
  }, [fetchDecisions]);

  // Poll every 5 seconds while active
  useEffect(() => {
    if (!isActive) return;
    const interval = setInterval(() => void fetchDecisions(), 5000);
    return () => clearInterval(interval);
  }, [isActive, fetchDecisions]);

  if (loading) {
    return (
      <div className="mt-3 rounded-2xl bg-[#1A1A1A] p-3">
        <p className="text-xs text-[#777777]">// loading activity...</p>
      </div>
    );
  }

  // Filter out hold decisions — they're noise
  const actionableDecisions = decisions.filter((d) => d.action !== 'hold');

  if (actionableDecisions.length === 0) {
    return (
      <div className="mt-3 rounded-2xl bg-[#1A1A1A] p-3">
        <div className="flex items-center gap-2">
          <span className="h-2 w-2 animate-pulse rounded-full bg-[#00D4AA]" />
          <p className="text-xs text-[#777777]">// monitoring — {decisions.length > 0 ? `${decisions.length} evaluations, no signals yet` : 'waiting for market data...'}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="mt-3 space-y-1">
      <p className="px-1 text-xs font-semibold uppercase tracking-wider text-[#777777]">
        // live_activity — {actionableDecisions.length} signal{actionableDecisions.length !== 1 ? 's' : ''}
      </p>
      <div className="max-h-[240px] space-y-1 overflow-y-auto rounded-2xl bg-[#1A1A1A] p-2">
        {actionableDecisions.map((d) => {
          const config = ACTION_CONFIG[d.action] ?? ACTION_CONFIG.hold;
          const Icon = config.icon;
          return (
            <div
              key={d.id}
              className="flex items-start gap-2 rounded-xl px-2 py-1.5 text-xs transition-colors hover:bg-[#2D2D2D]"
            >
              <Icon
                className="mt-0.5 h-3 w-3 shrink-0"
                style={{ color: config.color }}
              />
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span
                    className="font-semibold"
                    style={{ color: config.color }}
                  >
                    {config.label}
                  </span>
                  <span className="text-[#777777]">{d.pair}</span>
                  <span className="text-[#3D3D3D]">·</span>
                  <span className="text-[#777777]">{d.strategy}</span>
                  {d.confidence > 0 && (
                    <>
                      <span className="text-[#3D3D3D]">·</span>
                      <span className="text-[#777777]">
                        {(d.confidence * 100).toFixed(0)}%
                      </span>
                    </>
                  )}
                  <span className="ml-auto shrink-0 text-[#3D3D3D]">
                    {formatTime(d.timestamp)}
                  </span>
                </div>
                {d.action !== 'hold' && (
                  <p className="mt-0.5 truncate text-[#777777]">{d.reasoning}</p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
