/**
 * Client-side technical indicator calculations.
 * Uses Wilder RSI and SMA-based Bollinger Bands.
 */

/** Calculate RSI using the Wilder smoothing method. */
export function calculateRSI(closes: number[], period: number): number[] {
  const result: number[] = new Array(closes.length).fill(NaN) as number[];
  if (closes.length < period + 1) return result;

  let avgGain = 0;
  let avgLoss = 0;

  // Seed with simple average of first `period` changes
  for (let i = 1; i <= period; i++) {
    const change = closes[i] - closes[i - 1];
    if (change > 0) avgGain += change;
    else avgLoss += Math.abs(change);
  }
  avgGain /= period;
  avgLoss /= period;

  result[period] = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);

  // Wilder smoothing for subsequent values
  for (let i = period + 1; i < closes.length; i++) {
    const change = closes[i] - closes[i - 1];
    const gain = change > 0 ? change : 0;
    const loss = change < 0 ? Math.abs(change) : 0;
    avgGain = (avgGain * (period - 1) + gain) / period;
    avgLoss = (avgLoss * (period - 1) + loss) / period;
    result[i] = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
  }

  return result;
}

/** Calculate Bollinger Bands using a simple moving average. */
export function calculateBollingerBands(
  closes: number[],
  period: number,
  stdDev: number,
): { upper: number[]; middle: number[]; lower: number[] } {
  const len = closes.length;
  const upper: number[] = new Array(len).fill(NaN) as number[];
  const middle: number[] = new Array(len).fill(NaN) as number[];
  const lower: number[] = new Array(len).fill(NaN) as number[];

  if (len < period) return { upper, middle, lower };

  for (let i = period - 1; i < len; i++) {
    let sum = 0;
    for (let j = i - period + 1; j <= i; j++) sum += closes[j];
    const sma = sum / period;

    let sqSum = 0;
    for (let j = i - period + 1; j <= i; j++) sqSum += (closes[j] - sma) ** 2;
    const sd = Math.sqrt(sqSum / period);

    middle[i] = sma;
    upper[i] = sma + stdDev * sd;
    lower[i] = sma - stdDev * sd;
  }

  return { upper, middle, lower };
}
