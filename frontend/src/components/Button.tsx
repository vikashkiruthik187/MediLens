import type { ButtonHTMLAttributes, ReactNode } from "react";

export type ButtonVariant =
  | "primary"
  | "secondary"
  | "subtle"
  | "floating"
  | "large-rounded";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  children: ReactNode;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    "bg-primary text-on-primary rounded-pill px-xl py-md text-button-md hover:bg-black-elevated active:opacity-90",
  secondary:
    "bg-canvas text-ink rounded-pill px-xl py-md text-button-md hover:bg-surface-pressed active:bg-surface-pressed",
  subtle:
    "bg-canvas-soft text-ink rounded-pill px-lg py-md text-button-md hover:bg-surface-pressed active:bg-surface-pressed",
  floating:
    "bg-canvas text-ink rounded-pill p-md text-button-md shadow-level-3 hover:bg-surface-pressed",
  "large-rounded":
    "bg-primary text-on-primary rounded-xl px-xl py-lg text-button-large hover:bg-black-elevated active:opacity-90",
};

export function Button({
  variant = "primary",
  className = "",
  type = "button",
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      className={`inline-flex min-h-[44px] items-center justify-center gap-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-40 ${VARIANT_CLASSES[variant]} ${className}`}
      {...rest}
    >
      {children}
    </button>
  );
}
