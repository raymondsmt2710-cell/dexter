import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { glossaryById } from "../glossary";

interface GlossaryTermProps {
  id: string;
  children?: ReactNode;
}

/** Tautan istilah ke glosarium; definisi pendek tampil sebagai tooltip. */
export default function GlossaryTerm({ id, children }: GlossaryTermProps) {
  const entry = glossaryById(id);
  if (!entry) {
    return <>{children ?? id}</>;
  }
  return (
    <Link
      to={`/glosarium?istilah=${encodeURIComponent(entry.id)}`}
      className="glossary-term"
      title={entry.definisi}
    >
      {children ?? entry.istilah}
    </Link>
  );
}
