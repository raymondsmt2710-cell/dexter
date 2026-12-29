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
  const dialogRef = useRef<HTMLDivElement | null>(null);
  const lastSheetRef = useRef<SheetKey | null>(null);

  useEffect(() => {
    if (!sheet) {
      const previous = lastSheetRef.current;
      lastSheetRef.current = null;
      const tab = previous ? tabRefs.current[previous] : null;
      if (tab && tab.getClientRects().length > 0) {
        tab.focus();
      }
      return;
    }
    lastSheetRef.current = sheet;
    closeRef.current?.focus();
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setSheet(null);
        return;
      }
      if (event.key !== "Tab") {
        return;
      }
      const root = dialogRef.current;
      if (!root) {
        return;
      }
      const focusables = Array.from(
        root.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      ).filter((element) => element.getClientRects().length > 0);
      if (focusables.length === 0) {
        event.preventDefault();
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      const active = document.activeElement;
      if (event.shiftKey) {
        if (active === first || !root.contains(active)) {
          event.preventDefault();
          last.focus();
        }
      } else if (active === last || !root.contains(active)) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("keydown", handleKey);
      document.body.style.overflow = previousOverflow;
    };
  }, [sheet]);

  useEffect(() => {
    if (typeof window === "undefined" || typeof window.matchMedia !== "function") {
      return;
    }
    const media = window.matchMedia("(max-width: 760px)");
    const handleChange = (event: MediaQueryListEvent) => {
      if (!event.matches) {
        setSheet(null);
      }
    };
    media.addEventListener?.("change", handleChange);
    return () => {
      media.removeEventListener?.("change", handleChange);
    };
  }, []);

  const closeSheet = () => {
    setSheet(null);
  };

  const sheetContent =
    sheet === "left" ? left : sheet === "assistant" ? assistant : sheet === "bottom" ? bottom : null;
  const backgroundInert = sheet ? true : undefined;

  return (
    <section className="workspace-shell" aria-label={title}>
      <aside className="ws-left" aria-label="Tahap dan lapisan" inert={backgroundInert}>
        {left}
      </aside>

      <section
        className="ws-canvas"
        aria-label={`Kanvas ${title}`}
        inert={backgroundInert}
      >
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

      <aside className="ws-assistant" aria-label="Asisten" inert={backgroundInert}>
        {assistant}
      </aside>

      <section
        className="ws-bottom"
        aria-label="Anggaran dan linimasa"
        inert={backgroundInert}
      >
        {bottom}
      </section>

      <div
        className="ws-mobile-tabs"
        role="group"
        aria-label="Panel ruang kerja"
        inert={backgroundInert}
      >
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
            ref={dialogRef}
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
