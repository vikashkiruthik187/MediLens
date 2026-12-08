import { ExternalLink, Calendar } from "lucide-react";

interface SourceChipProps {
  sourceName: string;
  sourceUrl: string;
  fetchedAt?: string | null;
}

export function SourceChip({ sourceName, sourceUrl, fetchedAt }: SourceChipProps) {
  const formattedDate = fetchedAt
    ? new Date(fetchedAt).toLocaleDateString(undefined, {
        year: "numeric",
        month: "short",
        day: "numeric",
      })
    : null;

  return (
    <div className="inline-flex flex-wrap items-center gap-sm rounded-pill bg-canvas-soft px-lg py-sm text-body-sm text-ink">
      <a
        href={sourceUrl}
        target="_blank"
        rel="noreferrer"
        className="inline-flex items-center gap-xs font-medium text-ink underline underline-offset-2 hover:text-body"
      >
        <span>{sourceName}</span>
        <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
      </a>
      {formattedDate && (
        <span className="inline-flex items-center gap-xxs text-body">
          <Calendar className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Label data fetched on {formattedDate}</span>
        </span>
      )}
    </div>
  );
}
