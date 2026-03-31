import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { AiAnalysisSection } from '@/components/reasoning/ai-analysis-section';
import { formatTimestamp } from '@/lib/utils';
import { ACTION_COLOURS } from '@/lib/constants';
import type { DecisionResponse } from '@/types/decision';

interface DecisionCardProps {
  decision: DecisionResponse;
}

export function DecisionCard({ decision }: DecisionCardProps) {
  void (ACTION_COLOURS[decision.action] ?? 'secondary'); // kept for future use
  const badgeClass =
    decision.action === 'open_short' || decision.action === 'close_short'
      ? 'rounded-2xl bg-[#FF6B35] text-white border-0'
      : decision.action === 'hold'
        ? 'rounded-2xl bg-[#3D3D3D] text-[#777777] border-0'
        : decision.action === 'rejected'
          ? 'rounded-2xl bg-[#FF4444]/20 text-[#FF4444] border-0'
          : 'rounded-2xl bg-[#00D4AA]/20 text-[#00D4AA] border-0';

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Badge className={badgeClass}>{decision.action}</Badge>
            <span className="text-sm font-medium">{decision.pair}</span>
            <span className="text-xs text-muted-foreground">{decision.strategy}</span>
          </div>
          <span className="text-xs text-muted-foreground">
            {formatTimestamp(decision.timestamp)}
          </span>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div>
          <div className="mb-1 flex items-center justify-between text-sm">
            <span className="text-muted-foreground">Confidence</span>
            <span className="font-medium">{(decision.confidence * 100).toFixed(0)}%</span>
          </div>
          <Progress value={decision.confidence * 100} className="h-2" />
        </div>

        {Object.keys(decision.indicators).length > 0 && (
          <div className="rounded-2xl bg-muted/30 p-3">
            <div className="grid grid-cols-2 gap-2 text-sm">
              {Object.entries(decision.indicators).map(([key, value]) => (
                <div key={key} className="flex justify-between">
                  <span className="text-muted-foreground">{key}</span>
                  <span className="font-mono">{typeof value === 'number' ? value.toFixed(4) : String(value)}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        <p className="text-sm text-muted-foreground">{decision.reasoning}</p>

        {decision.ai_analysis && <AiAnalysisSection analysis={decision.ai_analysis} />}
      </CardContent>
    </Card>
  );
}
