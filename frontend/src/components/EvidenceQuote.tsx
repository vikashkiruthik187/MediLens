import type { EvidenceSnippet } from "../lib/api";
import { SourceChip } from "./SourceChip";

interface EvidenceQuoteProps {
  evidence: EvidenceSnippet;
}

export function EvidenceQuote({ evidence }: EvidenceQuoteProps) {
  return (
    <blockquote className="rounded-xl bg-canvas-soft p-lg space-y-md border-l-4 border-primary">
      <div className="flex items-center justify-between gap-md">
        <span className="text-caption uppercase tracking-wide font-medium text-body">
          Section: {evidence.section.replace("_", " ")}
        </span>
      </div>
      <p className="text-body-md text-ink leading-6">"{evidence.quote}"</p>
      <SourceChip
        sourceName={evidence.source_name}
        sourceUrl={evidence.source_url}
        fetchedAt={evidence.fetched_at}
      />
    </blockquote>
  );
}
