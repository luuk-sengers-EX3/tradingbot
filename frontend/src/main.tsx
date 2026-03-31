import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './globals.css';
import { App } from '@/App';
import { WebSocketProvider } from '@/context/websocket-context';
import { Toaster } from '@/components/ui/toaster';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <WebSocketProvider>
      <App />
      <Toaster />
    </WebSocketProvider>
  </StrictMode>,
);
