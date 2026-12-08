import { AlertTriangle, Info } from "lucide-react";

interface SeverityBadgeProps {
  found: boolean;
}

export function SeverityBadge({ found }: SeverityBadgeProps) {
  if (found) {
    return (
      <span className="inline-flex items-center gap-xs rounded-pill bg-primary px-md py-xs text-body-sm-strong text-on-primary">
        <AlertTriangle className="h-4 w-4" aria-hidden="true" />
        <span>Label evidence found</span>
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-xs rounded-pill bg-canvas-soft px-md py-xs text-body-sm-strong text-ink">
      <Info className="h-4 w-4" aria-hidden="true" />
      <span>No evidence in checked sources</span>
    </span>
  );
}
