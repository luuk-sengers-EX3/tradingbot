export function getRefreshRate(): number {
  if (typeof window === 'undefined') return 2000;
  const stored = localStorage.getItem('refreshRate');
  return stored ? Math.max(500, parseInt(stored, 10) || 2000) : 2000;
}

export function setRefreshRate(ms: number): void {
  if (typeof window !== 'undefined') {
    localStorage.setItem('refreshRate', String(Math.max(500, ms)));
  }
}
