import { createBrowserRouter, RouterProvider } from 'react-router-dom';
import { AppLayout } from '@/components/layout/app-layout';
import { DashboardPage } from '@/pages/dashboard-page';
import { ReasoningPage } from '@/pages/reasoning-page';
import { MarketPage } from '@/pages/market-page';
import { SettingsPage } from '@/pages/settings-page';
import { BotSettingsPage } from '@/pages/bot-settings-page';
import { BacktestPage } from '@/pages/backtest-page';
import { CurrencyProvider } from '@/context/currency-context';

const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      { path: '/', element: <DashboardPage /> },
      { path: '/reasoning', element: <ReasoningPage /> },
      { path: '/market', element: <MarketPage /> },
      { path: '/settings', element: <SettingsPage /> },
      { path: '/bots', element: <BotSettingsPage /> },
      { path: '/backtest', element: <BacktestPage /> },
    ],
  },
]);

export function App() {
  return (
    <CurrencyProvider>
      <RouterProvider router={router} />
    </CurrencyProvider>
  );
}
