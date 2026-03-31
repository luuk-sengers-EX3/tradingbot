import { useEffect } from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Brain, CandlestickChart, Settings, Bot, FlaskConical } from 'lucide-react';
import { cn } from '@/lib/utils';
import { useBotStatus } from '@/hooks/use-bot-status';
import { useBots } from '@/hooks/use-bots';
import { StatusIndicator } from '@/components/shared/status-indicator';

const NAV_ITEMS = [
  { to: '/', label: 'dashboard', icon: LayoutDashboard },
  { to: '/reasoning', label: 'reasoning', icon: Brain },
  { to: '/market', label: 'market', icon: CandlestickChart },
  { to: '/bots', label: 'bots', icon: Bot },
  { to: '/backtest', label: 'backtest', icon: FlaskConical },
  { to: '/settings', label: 'settings', icon: Settings },
];

export function Sidebar() {
  const { botStatus } = useBotStatus();
  const { bots, fetchBots } = useBots();

  useEffect(() => {
    void fetchBots();
  }, [fetchBots]);

  return (
    <aside className="flex h-screen w-60 flex-col bg-background">
      <div className="flex h-14 items-center px-4">
        <h1 className="font-display text-xl font-semibold uppercase tracking-wide">Kraken Short Bot</h1>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto p-3">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-2xl px-3 py-2 text-sm font-medium transition-colors',
                isActive
                  ? 'bg-[#2D2D2D] text-white [&_svg]:text-[#FF6B35]'
                  : 'text-[#777777] hover:bg-[#2D2D2D]/50 hover:text-white',
              )
            }
          >
            <Icon className="h-4 w-4" />
            {label}
          </NavLink>
        ))}

        {bots.length > 0 && (
          <div className="pt-3">
            <p className="mb-1 px-3 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Bots
            </p>
            <div className="space-y-0.5">
              {bots.map((bot) => (
                <NavLink
                  key={bot.id}
                  to="/bots"
                  className="flex items-center gap-2 rounded-2xl px-3 py-1.5 text-sm text-[#777777] transition-colors hover:bg-[#2D2D2D]/50 hover:text-white"
                >
                  <span
                    className={cn(
                      'h-2 w-2 shrink-0 rounded-full',
                      bot.is_active ? 'bg-[#00D4AA]' : 'bg-[#FF4444]',
                    )}
                  />
                  <span className="truncate">{bot.name}</span>
                  <span className="ml-auto shrink-0 text-xs opacity-60">{bot.active_pair}</span>
                </NavLink>
              ))}
            </div>
          </div>
        )}
      </nav>

      <div className="p-4">
        <StatusIndicator
          status={botStatus?.active ? 'running' : 'stopped'}
          label={botStatus?.active ? 'Running' : 'Stopped'}
        />
      </div>
    </aside>
  );
}
