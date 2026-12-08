import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ArrowLeft, Check, X } from "lucide-react";
import { api, type ScanCandidate, type ScanResponse } from "../lib/api";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ConfidenceBadge } from "../components/ConfidenceBadge";
import { DisclaimerBanner } from "../components/DisclaimerBanner";

export function ConfirmMatchPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const scan = (location.state as { scan?: ScanResponse } | null)?.scan;
  const [rejectedIds, setRejectedIds] = useState<number[]>([]);
  const [confirmingId, setConfirmingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!scan) {
    return (
      <div className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl space-y-xl">
        <Card variant="soft-tinted" className="space-y-md">
          <h1 className="font-display text-display-md font-bold text-ink">
            No scan to confirm
          </h1>
          <p className="text-body-md text-body">
            Start by searching, uploading a medicine photo, or speaking a medicine name.
          </p>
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

  const remainingCandidates = scan.candidates.filter(
    (c) => !rejectedIds.includes(c.drug.id)
  );

  const handleConfirm = async (candidate: ScanCandidate) => {
    setConfirmingId(candidate.drug.id);
    setError(null);
    try {
      await api.confirmScan({
        input_type: scan.input_type,
        raw_input: scan.extracted_text || "scan",
        matched_drug_id: candidate.drug.id,
        confidence: candidate.confidence,
      });
      navigate(`/drugs/${candidate.drug.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not confirm selection.");
    } finally {
      setConfirmingId(null);
    }
  };

  return (
    <div className="mx-auto max-w-[1200px] px-lg py-3xl lg:px-3xl space-y-2xl">
      <div className="space-y-md">
        <Link
          to="/"
          className="inline-flex items-center gap-xs text-body-sm-strong text-body hover:text-ink"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>Back to search</span>
        </Link>
        <h1 className="font-display text-display-xl font-bold text-ink">
          Confirm medicine match
        </h1>
        {scan.extracted_text && (
          <p className="text-body-md text-body">
            Detected {scan.input_type} text:{" "}
            <span className="font-medium text-ink">"{scan.extracted_text}"</span>
          </p>
        )}
      </div>

      <DisclaimerBanner text={scan.disclaimer} />

      {error && (
        <div role="alert" className="rounded-xl bg-canvas-soft p-lg text-body-sm text-ink border border-ink">
          {error}
        </div>
      )}

      {!scan.identified || remainingCandidates.length === 0 ? (
        <Card variant="soft-tinted" className="space-y-lg">
          <h2 className="font-display text-display-md font-bold text-ink">
            We could not identify this medicine
          </h2>
          <p className="text-body-md text-body">
            MediLens never guesses when confidence is low. Please type the generic or
            brand name printed on the package instead.
          </p>
          <Link
            to="/"
            className="inline-flex min-h-[44px] items-center justify-center rounded-pill bg-primary px-xl py-md text-button-md text-on-primary"
          >
            Type medicine name
          </Link>
        </Card>
      ) : (
        <div className="space-y-lg">
          {remainingCandidates.map((cand) => (
            <Card
              key={cand.drug.id}
              variant="elevated"
              className="flex flex-col md:flex-row md:items-center justify-between gap-lg"
            >
              <div className="space-y-xs">
                <div className="flex flex-wrap items-center gap-md">
                  <h2 className="font-display text-display-md font-bold text-ink">
                    {cand.drug.generic_name}
                  </h2>
                  <ConfidenceBadge confidence={cand.confidence} />
                </div>
                {cand.drug.brand_names.length > 0 && (
                  <p className="text-body-sm text-body">
                    Brand names: {cand.drug.brand_names.join(", ")}
                  </p>
                )}
                <p className="text-caption text-body">Matched on: {cand.matched_on}</p>
              </div>

              <div className="flex flex-wrap items-center gap-md">
                <Button
                  variant="subtle"
                  onClick={() => setRejectedIds((prev) => [...prev, cand.drug.id])}
                >
                  <X className="h-4 w-4" />
                  <span>Not this</span>
                </Button>
                <Button
                  variant="primary"
                  disabled={confirmingId === cand.drug.id}
                  onClick={() => handleConfirm(cand)}
                >
                  <Check className="h-4 w-4" />
                  <span>{confirmingId === cand.drug.id ? "Confirming..." : "This is it"}</span>
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
