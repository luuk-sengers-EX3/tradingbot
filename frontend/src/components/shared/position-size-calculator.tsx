interface PositionSizeCalculatorProps {
  equity: number;
  riskPct: number;
  stopLossPct: number;
  takeProfitPct: number;
  maxPositionSize: number;
}

export function PositionSizeCalculator({
  equity,
  riskPct,
  stopLossPct,
  takeProfitPct,
  maxPositionSize,
}: PositionSizeCalculatorProps) {
  const riskAmount = equity * (riskPct / 100);
  const positionSize =
    stopLossPct > 0 ? riskAmount / (stopLossPct / 100) : 0;
  const maxAllowed = equity * maxPositionSize;
  const effectivePosition = Math.min(positionSize, maxAllowed);
  const potentialProfit =
    takeProfitPct > 0 ? effectivePosition * (takeProfitPct / 100) : 0;
  const rrRatio = riskAmount > 0 ? potentialProfit / riskAmount : 0;

  return (
    <div className="rounded-2xl border border-[#2D2D2D] bg-[#1A1A1A] p-4 space-y-3">
      <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
        Position Size Preview
      </p>
      <div className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-4">
        <div>
          <p className="text-xs text-[#777777]">Risk Amount</p>
          <p className="font-semibold text-[#FFFFFF]">
            ${riskAmount.toLocaleString('en-US', { maximumFractionDigits: 2 })}
          </p>
        </div>
        <div>
          <p className="text-xs text-[#777777]">Position Size</p>
          <p className="font-semibold text-[#FFFFFF]">
            ${effectivePosition.toLocaleString('en-US', { maximumFractionDigits: 2 })}
            {positionSize > maxAllowed && (
              <span className="ml-1 text-xs text-[#FF6B35]">(capped)</span>
            )}
          </p>
        </div>
        <div>
          <p className="text-xs text-[#777777]">Potential Profit</p>
          <p className="font-semibold text-[#00D4AA]">
            ${potentialProfit.toLocaleString('en-US', { maximumFractionDigits: 2 })}
          </p>
        </div>
        <div>
          <p className="text-xs text-[#777777]">R:R Ratio</p>
          <p className={`font-semibold ${rrRatio >= 2 ? 'text-[#00D4AA]' : rrRatio >= 1 ? 'text-[#FFFFFF]' : 'text-[#FF4444]'}`}>
            1:{rrRatio.toFixed(1)}
          </p>
        </div>
      </div>
    </div>
  );
}
