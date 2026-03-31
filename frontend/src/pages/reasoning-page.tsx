import { useState } from 'react';
import { useDecisions } from '@/hooks/use-decisions';
import { DecisionCard } from '@/components/reasoning/decision-card';
import { DecisionFilters } from '@/components/reasoning/decision-filters';
import { PaginationControls } from '@/components/shared/pagination-controls';
import { EmptyState } from '@/components/shared/empty-state';
import { ErrorBanner } from '@/components/shared/error-banner';
import { LoadingSkeleton } from '@/components/shared/loading-skeleton';
import { Button } from '@/components/ui/button';
import { apiDelete } from '@/lib/api';
import { Brain, Trash2 } from 'lucide-react';

export function ReasoningPage() {
  const {
    data,
    isLoading,
    error,
    filters,
    setFilters,
    refetch,
    hasNewDecisions,
    dismissNewDecisions,
  } = useDecisions();

  const [isClearing, setIsClearing] = useState(false);

  async function handleClearAll() {
    if (!window.confirm('Delete all decisions? This cannot be undone.')) return;
    setIsClearing(true);
    try {
      await apiDelete('/decisions');
      await refetch();
    } finally {
      setIsClearing(false);
    }
  }

  const totalPages = data ? Math.ceil(data.total / data.per_page) : 1;

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-4">
        <DecisionFilters filters={filters} onFilterChange={setFilters} />
        <Button
          onClick={() => void handleClearAll()}
          disabled={isClearing || !data || data.total === 0}
          className="shrink-0 rounded-2xl bg-[#3D2020] text-[#FF4444] hover:bg-[#4D2828] disabled:opacity-40"
        >
          <Trash2 className="mr-2 h-4 w-4" />
          {isClearing ? 'Clearing...' : 'Clear All'}
        </Button>
      </div>

      {hasNewDecisions && (
        <div className="flex items-center justify-center rounded-2xl bg-accent/50 px-4 py-2">
          <Button variant="ghost" size="sm" onClick={dismissNewDecisions}>
            New decisions available \u2014 click to refresh
          </Button>
        </div>
      )}

      {error && <ErrorBanner message={error} />}

      {isLoading && <LoadingSkeleton variant="card" count={3} />}

      {!isLoading && data && data.items.length === 0 && (
        <EmptyState
          icon={Brain}
          title="No trade decisions yet"
          description="Start the bot to begin generating decisions."
        />
      )}

      {!isLoading && data && data.items.length > 0 && (
        <>
          <div className="space-y-4">
            {data.items.map((d) => (
              <DecisionCard key={d.id} decision={d} />
            ))}
          </div>
          <PaginationControls
            page={filters.page ?? 1}
            totalPages={totalPages}
            onPageChange={(page) => setFilters({ ...filters, page })}
          />
        </>
      )}
    </div>
  );
}
