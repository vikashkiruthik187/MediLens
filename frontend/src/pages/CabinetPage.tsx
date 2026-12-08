import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { GitCompare, Trash2 } from "lucide-react";
import { api, type CabinetItem } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { DisclaimerBanner } from "../components/DisclaimerBanner";

export function CabinetPage() {
  const { user } = useAuth();
  const [items, setItems] = useState<CabinetItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    setLoading(true);
    api
      .listCabinet()
      .then(setItems)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load cabinet."))
      .finally(() => setLoading(false));
  }, [user]);

  const handleRemove = async (id: number) => {
    try {
      await api.removeFromCabinet(id);
      setItems((prev) => prev.filter((item) => item.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to remove item.");
    }
  };

  if (!user) {
    return (
      <div className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl space-y-xl">
        <Card variant="soft-tinted" className="space-y-lg">
          <h1 className="font-display text-display-lg font-bold text-ink">
            Personal medicine cabinet
          </h1>
          <p className="text-body-md text-body">
            Sign in or create an account to save medicines and check them for interactions
            in one click.
          </p>
          <Link
            to="/auth?mode=login"
            className="inline-flex min-h-[44px] items-center justify-center rounded-pill bg-primary px-xl py-md text-button-md text-on-primary"
          >
            Log in to view cabinet
          </Link>
        </Card>
      </div>
    );
  }

  const allIds = items.map((i) => i.drug.id).join(",");

  return (
    <div className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl space-y-2xl">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-lg">
        <div>
          <h1 className="font-display text-display-xl font-bold text-ink">
            Medicine cabinet
          </h1>
          <p className="text-body-md text-body">
            Saved medicines for {user.email}
          </p>
        </div>

        {items.length >= 2 && (
          <Link
            to={`/interactions?ids=${allIds}`}
            className="inline-flex min-h-[44px] items-center gap-sm rounded-pill bg-primary px-xl py-md text-button-md text-on-primary hover:bg-black-elevated"
          >
            <GitCompare className="h-4 w-4" />
            <span>Check all interactions</span>
          </Link>
        )}
      </div>

      <DisclaimerBanner />

      {error && (
        <div role="alert" className="rounded-xl bg-canvas-soft p-lg text-body-sm text-ink border border-ink">
          {error}
        </div>
      )}

      {loading ? (
        <p className="text-body-md text-body">Loading cabinet...</p>
      ) : items.length === 0 ? (
        <Card variant="soft-tinted" className="space-y-md">
          <p className="text-body-md text-ink font-medium">Your cabinet is empty.</p>
          <p className="text-body-sm text-body">
            Search for a medicine and click "Save to cabinet" on its label page.
          </p>
          <Link
            to="/"
            className="inline-flex min-h-[44px] items-center justify-center rounded-pill bg-primary px-xl py-md text-button-md text-on-primary"
          >
            Find a medicine
          </Link>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-lg md:grid-cols-2">
          {items.map((item) => (
            <Card key={item.id} variant="elevated" className="flex flex-col justify-between gap-lg">
              <div className="space-y-xs">
                <Link
                  to={`/drugs/${item.drug.id}`}
                  className="font-display text-display-sm font-bold text-ink hover:underline"
                >
                  {item.drug.generic_name}
                </Link>
                {item.drug.brand_names.length > 0 && (
                  <p className="text-body-sm text-body">
                    Brands: {item.drug.brand_names.join(", ")}
                  </p>
                )}
                {item.note && <p className="text-body-sm text-ink">{item.note}</p>}
              </div>
              <div className="flex items-center justify-between pt-md border-t border-canvas-soft">
                <Link
                  to={`/drugs/${item.drug.id}`}
                  className="text-body-sm-strong text-ink underline underline-offset-4"
                >
                  Open label
                </Link>
                <Button variant="subtle" onClick={() => handleRemove(item.id)}>
                  <Trash2 className="h-4 w-4" />
                  <span>Remove</span>
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
