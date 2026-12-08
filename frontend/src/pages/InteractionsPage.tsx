import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { Plus, Search, X } from "lucide-react";
import {
  api,
  type DrugSummary,
  type InteractionCheckResponse,
} from "../lib/api";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { EvidenceQuote } from "../components/EvidenceQuote";
import { SeverityBadge } from "../components/SeverityBadge";

export function InteractionsPage() {
  const [searchParams] = useSearchParams();
  const [selected, setSelected] = useState<DrugSummary[]>([]);
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<DrugSummary[]>([]);
  const [result, setResult] = useState<InteractionCheckResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const addParam = searchParams.get("add");
    const idsParam = searchParams.get("ids");
    const toLoad: number[] = [];
    if (addParam) toLoad.push(Number(addParam));
    if (idsParam) {
      idsParam
        .split(",")
        .map((n) => Number(n.trim()))
        .filter((n) => !Number.isNaN(n) && n > 0)
        .forEach((n) => toLoad.push(n));
    }
    if (toLoad.length === 0) return;

    Promise.all(toLoad.map((id) => api.getDrugLabel(id).then((r) => r.drug)))
      .then((drugs) => {
        setSelected((prev) => {
          const existingIds = new Set(prev.map((d) => d.id));
          const merged = [...prev];
          for (const d of drugs) {
            if (!existingIds.has(d.id)) {
              merged.push(d);
              existingIds.add(d.id);
            }
          }
          return merged;
        });
      })
      .catch(() => {});
  }, [searchParams]);

  const handleSearch = async (e: FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setError(null);
    try {
      const res = await api.searchDrugs(query.trim());
      setSuggestions(res.results.map((r) => r.drug));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed.");
    }
  };

  const addDrug = (drug: DrugSummary) => {
    if (!selected.some((d) => d.id === drug.id)) {
      setSelected((prev) => [...prev, drug]);
    }
    setQuery("");
    setSuggestions([]);
    setResult(null);
  };

  const removeDrug = (id: number) => {
    setSelected((prev) => prev.filter((d) => d.id !== id));
    setResult(null);
  };

  const handleCheck = async () => {
    if (selected.length < 2) {
      setError("Select at least 2 medicines to check interactions.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await api.checkInteractions(selected.map((d) => d.id));
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Interaction check failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl space-y-2xl">
      <div className="space-y-md">
        <h1 className="font-display text-display-xl font-bold text-ink">
          Interaction checker
        </h1>
        <p className="text-body-lg text-body max-w-2xl">
          Select two or more medicines to search their official drug-interaction label
          sections for cited evidence.
        </p>
      </div>

      <DisclaimerBanner />

      <Card variant="elevated" className="space-y-lg">
        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-md">
          <div className="flex flex-1 items-center gap-md rounded-md bg-canvas-soft px-lg py-md">
            <Search className="h-5 w-5 text-body shrink-0" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Add a medicine (e.g. Warfarin, Aspirin, Ibuprofen)"
              className="w-full bg-transparent text-body-md text-ink placeholder:text-mute focus:outline-none"
            />
          </div>
          <Button type="submit" variant="subtle">
            Find medicine
          </Button>
        </form>

        {suggestions.length > 0 && (
          <div className="flex flex-wrap gap-sm">
            {suggestions.slice(0, 6).map((drug) => (
              <button
                key={drug.id}
                type="button"
                onClick={() => addDrug(drug)}
                className="inline-flex min-h-[44px] items-center gap-xs rounded-pill bg-canvas-soft px-lg py-sm text-body-sm-strong text-ink hover:bg-surface-pressed"
              >
                <Plus className="h-4 w-4" />
                <span>{drug.generic_name}</span>
              </button>
            ))}
          </div>
        )}

        <div className="space-y-sm">
          <p className="text-body-sm-strong text-ink">
            Selected medicines ({selected.length})
          </p>
          {selected.length === 0 ? (
            <p className="text-body-sm text-body">
              No medicines selected yet. Add at least two above.
            </p>
          ) : (
            <div className="flex flex-wrap gap-sm">
              {selected.map((drug) => (
                <span
                  key={drug.id}
                  className="inline-flex min-h-[44px] items-center gap-sm rounded-pill bg-primary px-lg py-sm text-body-sm-strong text-on-primary"
                >
                  <span>{drug.generic_name}</span>
                  <button
                    type="button"
                    aria-label={`Remove ${drug.generic_name}`}
                    onClick={() => removeDrug(drug.id)}
                    className="rounded-full p-xxs hover:bg-black-elevated"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </span>
              ))}
            </div>
          )}
        </div>

        <div>
          <Button
            variant="primary"
            disabled={selected.length < 2 || loading}
            onClick={handleCheck}
          >
            {loading ? "Checking labels..." : "Check interactions"}
          </Button>
        </div>

        {error && (
          <div role="alert" className="rounded-md bg-canvas-soft p-md text-body-sm text-ink border border-ink">
            {error}
          </div>
        )}
      </Card>

      {result && (
        <div className="space-y-xl">
          <h2 className="font-display text-display-md font-bold text-ink">
            Pairwise label evidence
          </h2>
          {result.pairs.map((pair) => (
            <Card key={`${pair.drug_a_id}-${pair.drug_b_id}`} variant="content" className="space-y-lg">
              <div className="flex flex-wrap items-center justify-between gap-md">
                <h3 className="font-display text-display-sm font-bold text-ink">
                  {pair.drug_a_name} + {pair.drug_b_name}
                </h3>
                <SeverityBadge found={pair.found} />
              </div>

              <p className="text-body-md text-ink">{pair.message}</p>

              {pair.evidence.length > 0 && (
                <div className="space-y-md">
                  {pair.evidence.map((ev, i) => (
                    <EvidenceQuote key={i} evidence={ev} />
                  ))}
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
