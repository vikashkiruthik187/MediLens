import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, BookmarkPlus, Check, GitCompare } from "lucide-react";
import { api, type DrugLabelResponse } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { SourceChip } from "../components/SourceChip";
import { Tabs } from "../components/Tabs";

const TAB_ORDER = [
  { id: "indications", label: "Overview" },
  { id: "warnings", label: "Warnings" },
  { id: "contraindications", label: "Contraindications" },
  { id: "adverse_reactions", label: "Adverse reactions" },
  { id: "drug_interactions", label: "Interactions" },
];

export function DrugDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [data, setData] = useState<DrugLabelResponse | null>(null);
  const [activeTab, setActiveTab] = useState("indications");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    setError(null);
    api
      .getDrugLabel(Number(id))
      .then((res) => {
        setData(res);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Could not load medicine label.");
      })
      .finally(() => setLoading(false));
  }, [id]);

  const handleSaveToCabinet = async () => {
    if (!data) return;
    if (!user) {
      navigate("/auth?mode=login");
      return;
    }
    try {
      await api.addToCabinet(data.drug.id);
      setSaved(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save to cabinet.");
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl">
        <p className="text-body-md text-body">Loading official label...</p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl space-y-lg">
        <Card variant="soft-tinted" className="space-y-md">
          <p className="text-body-md text-ink">{error || "Medicine not found."}</p>
          <Link
            to="/"
            className="inline-flex min-h-[44px] items-center gap-xs rounded-pill bg-primary px-xl py-md text-button-md text-on-primary"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Back to search</span>
          </Link>
        </Card>
      </div>
    );
  }

  const activeSection = data.sections.find((s) => s.section_type === activeTab);
  const firstSection = data.sections[0];

  return (
    <div className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl space-y-2xl">
      <div className="space-y-lg">
        <Link
          to="/"
          className="inline-flex items-center gap-xs text-body-sm-strong text-body hover:text-ink"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>Back to search</span>
        </Link>

        <div className="flex flex-col md:flex-row md:items-start justify-between gap-xl">
          <div className="space-y-md">
            <h1 className="font-display text-display-xl font-bold text-ink">
              {data.drug.generic_name}
            </h1>
            {data.drug.brand_names.length > 0 && (
              <p className="text-body-lg text-body">
                Brand names: {data.drug.brand_names.join(", ")}
              </p>
            )}
            {firstSection && (
              <SourceChip
                sourceName={firstSection.source_name}
                sourceUrl={firstSection.source_url}
                fetchedAt={firstSection.fetched_at}
              />
            )}
          </div>

          <div className="flex flex-wrap items-center gap-md">
            <Button variant="subtle" onClick={handleSaveToCabinet} disabled={saved}>
              {saved ? <Check className="h-4 w-4" /> : <BookmarkPlus className="h-4 w-4" />}
              <span>{saved ? "Saved to cabinet" : "Save to cabinet"}</span>
            </Button>
            <Link
              to={`/interactions?add=${data.drug.id}`}
              className="inline-flex min-h-[44px] items-center gap-sm rounded-pill bg-primary px-xl py-md text-button-md text-on-primary hover:bg-black-elevated"
            >
              <GitCompare className="h-4 w-4" />
              <span>Check interactions</span>
            </Link>
          </div>
        </div>
      </div>

      <DisclaimerBanner text={data.disclaimer} />

      <div className="space-y-xl">
        <Tabs items={TAB_ORDER} activeId={activeTab} onChange={setActiveTab} />

        <Card variant="content" className="space-y-lg">
          {activeSection ? (
            <>
              <p className="text-body-md text-ink leading-7 whitespace-pre-line">
                {activeSection.text}
              </p>
              <div className="pt-md border-t border-canvas-soft">
                <SourceChip
                  sourceName={activeSection.source_name}
                  sourceUrl={activeSection.source_url}
                  fetchedAt={activeSection.fetched_at}
                />
              </div>
            </>
          ) : (
            <p className="text-body-md text-body">
              No text was provided for this section in the stored label record.
            </p>
          )}
        </Card>
      </div>
    </div>
  );
}
