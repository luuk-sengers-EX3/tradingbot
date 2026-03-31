import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { ChevronDown, ChevronUp } from 'lucide-react';

interface AiAnalysisSectionProps {
  analysis: string;
}

export function AiAnalysisSection({ analysis }: AiAnalysisSectionProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="mt-3">
      <Button
        variant="ghost"
        size="sm"
        onClick={() => setExpanded(!expanded)}
        className="mb-2 text-muted-foreground"
      >
        {expanded ? (
          <ChevronUp className="mr-1 h-4 w-4" />
        ) : (
          <ChevronDown className="mr-1 h-4 w-4" />
        )}
        AI Analysis
      </Button>
      {expanded && (
        <div className="rounded-2xl bg-muted/50 p-3 text-sm text-muted-foreground whitespace-pre-wrap">
          {analysis}
        </div>
      )}
    </div>
  );
}
