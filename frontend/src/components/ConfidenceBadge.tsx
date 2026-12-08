import { CheckCircle2, AlertCircle, HelpCircle } from "lucide-react";

interface ConfidenceBadgeProps {
  confidence: number;
}

export function ConfidenceBadge({ confidence }: ConfidenceBadgeProps) {
  const pct = Math.round(confidence * 100);

  if (confidence >= 0.85) {
    return (
      <span className="inline-flex items-center gap-xs rounded-pill bg-primary px-md py-xs text-body-sm-strong text-on-primary">
        <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
        <span>High match ({pct}%)</span>
      </span>
    );
  }

  if (confidence >= 0.65) {
    return (
      <span className="inline-flex items-center gap-xs rounded-pill bg-canvas-soft px-md py-xs text-body-sm-strong text-ink border border-ink">
        <AlertCircle className="h-4 w-4" aria-hidden="true" />
        <span>Moderate match ({pct}%)</span>
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-xs rounded-pill bg-canvas-soft px-md py-xs text-body-sm-strong text-body">
      <HelpCircle className="h-4 w-4" aria-hidden="true" />
      <span>Low match ({pct}%)</span>
    </span>
  );
}
