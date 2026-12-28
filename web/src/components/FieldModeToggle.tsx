export const FIELD_MODE_STORAGE_KEY = "dexter-field-mode";

export function readFieldMode(): boolean {
  if (typeof window === "undefined") {
    return false;
  }
  try {
    return window.localStorage.getItem(FIELD_MODE_STORAGE_KEY) === "1";
  } catch {
    return false;
  }
}

export function writeFieldMode(active: boolean): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    if (active) {
      window.localStorage.setItem(FIELD_MODE_STORAGE_KEY, "1");
    } else {
      window.localStorage.removeItem(FIELD_MODE_STORAGE_KEY);
    }
  } catch {
    // Mode lapangan tetap berfungsi selama sesi walau penyimpanan diblokir.
  }
}

interface FieldModeToggleProps {
  active: boolean;
  onToggle: (next: boolean) => void;
}

/** Tombol header untuk mengaktifkan mode lapangan (tombol besar, kontras tinggi). */
export default function FieldModeToggle({ active, onToggle }: FieldModeToggleProps) {
  const label = active ? "Mode lapangan aktif" : "Mode lapangan";
  return (
    <button
      type="button"
      className="field-mode-toggle"
      aria-pressed={active}
      title={
        active
          ? "Matikan mode lapangan"
          : "Aktifkan mode lapangan: tombol lebih besar dan kontras tinggi"
      }
      onClick={() => onToggle(!active)}
    >
      {label}
    </button>
  );
}
