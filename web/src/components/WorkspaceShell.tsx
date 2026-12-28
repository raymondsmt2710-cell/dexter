import { useEffect, useRef, useState, type ReactNode } from "react";

type SheetKey = "left" | "assistant" | "bottom";

const SHEET_META: Record<SheetKey, { tab: string; title: string }> = {
  left: { tab: "Tahap", title: "Tahap & Lapisan" },
  assistant: { tab: "Asisten", title: "Asisten" },
  bottom: { tab: "Biaya", title: "Anggaran & Linimasa" },
};

const SHEET_KEYS: SheetKey[] = ["left", "assistant", "bottom"];

interface WorkspaceShellProps {
  title: string;
  kicker?: string;
  meta?: string;
  left: ReactNode;
  canvas: ReactNode;
  assistant: ReactNode;
  bottom: ReactNode;
}

/**
 * Kerangka ruang kerja: tahap/lapisan di kiri, kanvas di tengah, asisten di kanan,
 * anggaran & linimasa di bawah. Di ponsel panel dibuka lewat tab bawah sebagai lembar geser.
 */
export default function WorkspaceShell({
  title,
  kicker = "Ruang kerja",
  meta,
  left,
  canvas,
  assistant,
  bottom,
}: WorkspaceShellProps) {
  const [sheet, setSheet] = useState<SheetKey | null>(null);
  const tabRefs = useRef<Record<SheetKey, HTMLButtonElement | null>>({
    left: null,
    assistant: null,
    bottom: null,
  });
  const closeRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (!sheet) {
      return;
    }
    closeRef.current?.focus();
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        const current = sheet;
        setSheet(null);
        tabRefs.current[current]?.focus();
      }
    };
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("keydown", handleKey);
    };
  }, [sheet]);

  const closeSheet = () => {
    const current = sheet;
    setSheet(null);
    if (current) {
      tabRefs.current[current]?.focus();
    }
  };

  const sheetContent =
    sheet === "left" ? left : sheet === "assistant" ? assistant : sheet === "bottom" ? bottom : null;

  return (
    <section className="workspace-shell" aria-label={title}>
      <aside className="ws-left" aria-label="Tahap dan lapisan">
        {left}
      </aside>

      <section className="ws-canvas" aria-label={`Kanvas ${title}`}>
        <div className="ws-canvas-frame">
          <div className="ws-canvas-titlebar">
            <div>
              <p className="ws-panel-kicker">{kicker}</p>
              <h2>{title}</h2>
            </div>
            {meta && <span>{meta}</span>}
          </div>
          <div className="ws-canvas-body">{canvas}</div>
        </div>
      </section>

      <aside className="ws-assistant" aria-label="Asisten">
        {assistant}
      </aside>

      <section className="ws-bottom" aria-label="Anggaran dan linimasa">
        {bottom}
      </section>

      <div className="ws-mobile-tabs" role="group" aria-label="Panel ruang kerja">
        {SHEET_KEYS.map((key) => (
          <button
            key={key}
            type="button"
            className="ws-mobile-tab"
            aria-expanded={sheet === key}
            aria-controls={sheet === key ? `ws-sheet-${key}` : undefined}
            ref={(node) => {
              tabRefs.current[key] = node;
            }}
            onClick={() => setSheet(sheet === key ? null : key)}
          >
            {SHEET_META[key].tab}
          </button>
        ))}
      </div>

      {sheet && sheetContent && (
        <div className="ws-sheet" id={`ws-sheet-${sheet}`}>
          <button
            type="button"
            className="ws-sheet-backdrop"
            aria-label="Tutup panel"
            tabIndex={-1}
            onClick={closeSheet}
          />
          <div
            className="ws-sheet-panel"
            role="dialog"
            aria-modal="true"
            aria-labelledby="ws-sheet-title"
          >
            <div className="ws-sheet-header">
              <h2 id="ws-sheet-title">{SHEET_META[sheet].title}</h2>
              <button
                type="button"
                className="ws-sheet-close"
                ref={closeRef}
                onClick={closeSheet}
              >
                Tutup
              </button>
            </div>
            {sheetContent}
          </div>
        </div>
      )}
    </section>
  );
}
