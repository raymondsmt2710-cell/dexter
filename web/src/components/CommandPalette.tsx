import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { useNavigate } from "react-router-dom";

import { buildCommands, filterCommands } from "../commands";

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
}

/** Dialog command palette (Ctrl/Cmd + K) untuk berpindah halaman dengan cepat. */
export default function CommandPalette({ open, onClose }: CommandPaletteProps) {
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);

  const commands = useMemo(() => buildCommands(), []);
  const filtered = useMemo(
    () => filterCommands(query, commands),
    [query, commands],
  );

  useEffect(() => {
    if (!open) {
      setQuery("");
      setActiveIndex(0);
      return;
    }
    inputRef.current?.focus();
  }, [open]);

  useEffect(() => {
    setActiveIndex(0);
  }, [query]);

  if (!open) {
    return null;
  }

  const pilih = (to: string) => {
    onClose();
    navigate(to);
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "Escape") {
      event.preventDefault();
      onClose();
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActiveIndex((index) =>
        filtered.length === 0 ? 0 : (index + 1) % filtered.length,
      );
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIndex((index) =>
        filtered.length === 0 ? 0 : (index - 1 + filtered.length) % filtered.length,
      );
      return;
    }
    if (event.key === "Enter" && filtered.length > 0) {
      event.preventDefault();
      const target = filtered[activeIndex] ?? filtered[0];
      if (target) {
        pilih(target.to);
      }
    }
  };

  return (
    <div className="command-backdrop" role="presentation" onClick={onClose}>
      <div
        className="command-dialog"
        role="dialog"
        aria-modal="true"
        aria-label="Palet perintah Dexter"
        onClick={(event) => event.stopPropagation()}
        onKeyDown={handleKeyDown}
      >
        <div className="command-head">
          <label className="sr-only" htmlFor="command-palette-input">
            Cari halaman atau perintah
          </label>
          <input
            id="command-palette-input"
            ref={inputRef}
            type="search"
            value={query}
            placeholder="Cari halaman, mis. glosarium, RAB, alur proyek…"
            autoComplete="off"
            aria-controls="command-palette-list"
            aria-activedescendant={
              filtered[activeIndex]
                ? `command-item-${filtered[activeIndex].id}`
                : undefined
            }
            onChange={(event) => setQuery(event.target.value)}
          />
          <button
            type="button"
            className="dexter-button-tertiary command-close"
            onClick={onClose}
          >
            Tutup
          </button>
        </div>
        <p className="command-hint" id="command-palette-help">
          Panah atas/bawah memilih · Enter membuka · Esc menutup
        </p>
        <ul
          id="command-palette-list"
          className="command-list"
          role="listbox"
          aria-label="Hasil perintah"
          aria-describedby="command-palette-help"
        >
          {filtered.length === 0 ? (
            <li className="command-empty">Tidak ada halaman yang cocok.</li>
          ) : (
            filtered.map((command, index) => (
              <li key={command.id} role="presentation">
                <button
                  id={`command-item-${command.id}`}
                  type="button"
                  role="option"
                  aria-selected={index === activeIndex}
                  className={
                    index === activeIndex ? "command-item is-active" : "command-item"
                  }
                  onMouseEnter={() => setActiveIndex(index)}
                  onClick={() => pilih(command.to)}
                >
                  <span>{command.label}</span>
                  <small>
                    {command.group} · {command.to}
                  </small>
                </button>
              </li>
            ))
          )}
        </ul>
      </div>
    </div>
  );
}
