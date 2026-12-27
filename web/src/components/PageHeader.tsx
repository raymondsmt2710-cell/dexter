import type { ReactNode } from "react";

interface PageHeaderProps {
  eyebrow: string;
  title: string;
  lede?: string;
  notes?: ReactNode;
  actions?: ReactNode;
}

export default function PageHeader({
  eyebrow,
  title,
  lede,
  notes,
  actions,
}: PageHeaderProps) {
  return (
    <header className="page-header">
      <p className="eyebrow">{eyebrow}</p>
      <h1>{title}</h1>
      {lede && <p className="lede">{lede}</p>}
      {notes && <div className="page-header-notes">{notes}</div>}
      {actions && <div className="page-header-actions">{actions}</div>}
    </header>
  );
}
