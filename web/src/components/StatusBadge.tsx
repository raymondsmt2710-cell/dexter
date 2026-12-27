import type { ReactNode } from "react";

export type StatusTone = "ok" | "warn" | "danger" | "neutral" | "info";

interface StatusBadgeProps {
  tone?: StatusTone;
  children: ReactNode;
}

export default function StatusBadge({ tone = "neutral", children }: StatusBadgeProps) {
  return <span className={`status-badge status-badge-${tone}`}>{children}</span>;
}
