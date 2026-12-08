import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Trash2 } from "lucide-react";
import { api, type HistoryItem } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ConfidenceBadge } from "../components/ConfidenceBadge";

export function HistoryPage() {
  const { user } = useAuth();
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    setLoading(true);
    api
      .listHistory()
      .then(setItems)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load history."))
      .finally(() => setLoading(false));
  }, [user]);

  const handleDelete = async (id: number) => {
    await api.deleteHistoryItem(id);
    setItems((prev) => prev.filter((item) => item.id !== id));
  };

  const handleClearAll = async () => {
    await api.clearHistory();
    setItems([]);
  };

  if (!user) {
    return (
      <div className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl">
        <Card variant="soft-tinted" className="space-y-lg">
          <h1 className="font-display text-display-lg font-bold text-ink">
            Search & scan history
          </h1>
          <p className="text-body-md text-body">
            Log in to view or delete your past confirmed lookups. Raw photos and audio
            are never stored.
          </p>
          <Link
            to="/auth?mode=login"
            className="inline-flex min-h-[44px] items-center justify-center rounded-pill bg-primary px-xl py-md text-button-md text-on-primary"
          >
            Log in
          </Link>
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl space-y-2xl">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-lg">
        <div>
          <h1 className="font-display text-display-xl font-bold text-ink">
            Lookup history
          </h1>
          <p className="text-body-md text-body">
            Confirmed text, voice, and OCR lookups (no raw images or audio stored).
          </p>
        </div>
        {items.length > 0 && (
          <Button variant="subtle" onClick={handleClearAll}>
            <Trash2 className="h-4 w-4" />
            <span>Clear all history</span>
          </Button>
        )}
      </div>

      {error && (
        <div role="alert" className="rounded-xl bg-canvas-soft p-lg text-body-sm text-ink border border-ink">
          {error}
        </div>
      )}

      {loading ? (
        <p className="text-body-md text-body">Loading history...</p>
      ) : items.length === 0 ? (
        <Card variant="soft-tinted">
          <p className="text-body-md text-body">No confirmed lookups recorded yet.</p>
        </Card>
      ) : (
        <div className="space-y-md">
          {items.map((item) => (
            <Card
              key={item.id}
              variant="content"
              className="flex flex-col md:flex-row md:items-center justify-between gap-lg"
            >
              <div className="space-y-xs">
                <div className="flex flex-wrap items-center gap-sm">
                  <span className="rounded-pill bg-canvas-soft px-md py-xxs text-caption font-medium text-ink uppercase">
                    {item.input_type}
                  </span>
                  {item.matched_drug ? (
                    <Link
                      to={`/drugs/${item.matched_drug.id}`}
                      className="font-display text-display-sm font-bold text-ink hover:underline"
                    >
                      {item.matched_drug.generic_name}
                    </Link>
                  ) : (
                    <span className="text-body-md text-body">Unlinked drug</span>
                  )}
                  <ConfidenceBadge confidence={item.confidence} />
                </div>
                <p className="text-body-sm text-body">
                  Query: "{item.raw_input}" ·{" "}
                  {new Date(item.created_at).toLocaleString()}
                </p>
              </div>
              <Button variant="subtle" onClick={() => handleDelete(item.id)}>
                <Trash2 className="h-4 w-4" />
                <span>Delete</span>
              </Button>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
