import type { ReactNode } from "react";

interface AlertProps {
  title?: string;
  children: ReactNode;
}

export default function Alert({ title = "Perhatian", children }: AlertProps) {
  return (
    <div className="alert" role="alert">
      <strong>{title}.</strong> {children}
    </div>
  );
}
