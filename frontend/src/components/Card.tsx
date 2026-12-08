import type { ReactNode } from "react";

export type CardVariant = "content" | "elevated" | "soft-tinted" | "on-dark";

interface CardProps {
  variant?: CardVariant;
  className?: string;
  children: ReactNode;
}

const CARD_CLASSES: Record<CardVariant, string> = {
  content: "bg-canvas text-ink rounded-xl p-2xl border border-surface-pressed",
  elevated: "bg-canvas text-ink rounded-xl p-2xl shadow-level-1",
  "soft-tinted": "bg-canvas-soft text-ink rounded-xl p-2xl",
  "on-dark": "bg-ink text-on-dark rounded-xl p-2xl",
};

export function Card({ variant = "content", className = "", children }: CardProps) {
  return <div className={`${CARD_CLASSES[variant]} ${className}`}>{children}</div>;
}
