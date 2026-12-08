import { ShieldAlert } from "lucide-react";

interface DisclaimerBannerProps {
  text?: string;
  dark?: boolean;
}

const DEFAULT_DISCLAIMER =
  "Educational information only. Not medical advice. Consult a doctor or pharmacist.";

export function DisclaimerBanner({
  text = DEFAULT_DISCLAIMER,
  dark = false,
}: DisclaimerBannerProps) {
  return (
    <div
      role="note"
      aria-label="Medical disclaimer"
      className={`flex items-start gap-md rounded-xl p-lg text-body-sm ${
        dark
          ? "bg-black-elevated text-on-dark"
          : "bg-canvas-soft text-ink border border-surface-pressed"
      }`}
    >
      <ShieldAlert className="mt-xxs h-5 w-5 shrink-0" aria-hidden="true" />
      <p className="font-medium leading-5">{text}</p>
    </div>
  );
}
