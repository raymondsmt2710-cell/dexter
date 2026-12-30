import type { ReactNode } from "react";

import { usePreferences } from "../preferences";

interface LearningNoteProps {
  title?: string;
  children: ReactNode;
}

/** Catatan belajar singkat; hanya tampil bila preferensi mode belajar aktif. */
export default function LearningNote({ title = "Catatan belajar", children }: LearningNoteProps) {
  const { preferences } = usePreferences();
  if (!preferences.learningMode) {
    return null;
  }
  return (
    <aside className="learning-note" aria-label={title}>
      <p className="learning-note-title">
        <span aria-hidden="true">✦</span> {title}
      </p>
      <div className="learning-note-body">{children}</div>
    </aside>
  );
}
