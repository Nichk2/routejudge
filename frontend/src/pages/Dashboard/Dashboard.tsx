import { Card } from '@/components/ui';
import { useAppStore } from '@/store/useAppStore';
import { QueryInput } from './components/QueryInput';
import { ResultCard } from './components/ResultCard';
import { FeedbackButtons } from './components/FeedbackButtons';

export function Dashboard() {
  const currentQuery = useAppStore((s) => s.currentQuery);
  const isLoading = useAppStore((s) => s.isLoading);
  const error = useAppStore((s) => s.error);
  const lastRoute = useAppStore((s) => s.lastRoute);
  const lastQueryId = useAppStore((s) => s.lastQueryId);
  const setQuery = useAppStore((s) => s.setQuery);
  const submitQuery = useAppStore((s) => s.submitQuery);

  const handleSubmit = () => {
    if (!currentQuery.trim() || isLoading) return;
    void submitQuery();
  };

  return (
    <div className="flex flex-col gap-section">
      <QueryInput value={currentQuery} onChange={setQuery} onSubmit={handleSubmit} isLoading={isLoading} />

      {error && (
        <Card className="border-danger-200 bg-danger-50">
          <p className="text-body text-danger-600">{error}</p>
        </Card>
      )}

      {lastRoute && (
        <>
          <ResultCard result={lastRoute} />
          <FeedbackButtons key={lastQueryId} />
        </>
      )}
    </div>
  );
}
