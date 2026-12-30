/**
 * Preferensi tampilan Dexter yang disimpan lokal di peramban pengguna.
 *
 * Preferensi tidak dikirim ke server. Nilai diterapkan sebagai atribut
 * `data-*` pada elemen <html> agar CSS dapat menyesuaikan ukuran teks,
 * kontras tinggi, pengurangan gerak, dan mode belajar.
 */

import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

export type TextScale = "normal" | "besar" | "sangat-besar";

export interface Preferences {
  textScale: TextScale;
  highContrast: boolean;
  reduceMotion: boolean;
  learningMode: boolean;
}

export const PREFERENCES_STORAGE_KEY = "dexter-preferences";

export const DEFAULT_PREFERENCES: Preferences = {
  textScale: "normal",
  highContrast: false,
  reduceMotion: false,
  learningMode: false,
};

const TEXT_SCALES: TextScale[] = ["normal", "besar", "sangat-besar"];

function asBoolean(value: unknown): boolean {
  return value === true;
}

/** Baca preferensi dari penyimpanan; nilai rusak/asing diganti bawaan. */
export function parsePreferences(raw: string | null): Preferences {
  if (!raw) {
    return { ...DEFAULT_PREFERENCES };
  }
  try {
    const parsed = JSON.parse(raw) as Partial<Preferences> | null;
    if (!parsed || typeof parsed !== "object") {
      return { ...DEFAULT_PREFERENCES };
    }
    const textScale = TEXT_SCALES.includes(parsed.textScale as TextScale)
      ? (parsed.textScale as TextScale)
      : DEFAULT_PREFERENCES.textScale;
    return {
      textScale,
      highContrast: asBoolean(parsed.highContrast),
      reduceMotion: asBoolean(parsed.reduceMotion),
      learningMode: asBoolean(parsed.learningMode),
    };
  } catch {
    return { ...DEFAULT_PREFERENCES };
  }
}

export function readPreferences(): Preferences {
  if (typeof window === "undefined") {
    return { ...DEFAULT_PREFERENCES };
  }
  try {
    return parsePreferences(window.localStorage.getItem(PREFERENCES_STORAGE_KEY));
  } catch {
    return { ...DEFAULT_PREFERENCES };
  }
}

export function writePreferences(prefs: Preferences): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    window.localStorage.setItem(PREFERENCES_STORAGE_KEY, JSON.stringify(prefs));
  } catch {
    // Preferensi tetap berlaku selama sesi walau penyimpanan diblokir.
  }
}

/** Terapkan preferensi ke elemen akar (default <html>). */
export function applyPreferences(prefs: Preferences, root?: HTMLElement | null): void {
  if (typeof document === "undefined" && !root) {
    return;
  }
  const target = root ?? document.documentElement;
  if (!target) {
    return;
  }
  target.setAttribute("data-text-scale", prefs.textScale);
  target.setAttribute("data-contrast", prefs.highContrast ? "tinggi" : "normal");
  target.setAttribute("data-reduce-motion", prefs.reduceMotion ? "true" : "false");
  target.classList.toggle("learning-mode", prefs.learningMode);
}

interface PreferencesContextValue {
  preferences: Preferences;
  updatePreferences: (patch: Partial<Preferences>) => void;
  resetPreferences: () => void;
}

const PreferencesContext = createContext<PreferencesContextValue>({
  preferences: DEFAULT_PREFERENCES,
  updatePreferences: () => undefined,
  resetPreferences: () => undefined,
});

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const [preferences, setPreferences] = useState<Preferences>(() => readPreferences());

  useEffect(() => {
    writePreferences(preferences);
    applyPreferences(preferences);
  }, [preferences]);

  const value = useMemo<PreferencesContextValue>(
    () => ({
      preferences,
      updatePreferences: (patch) =>
        setPreferences((current) => ({ ...current, ...patch })),
      resetPreferences: () => setPreferences({ ...DEFAULT_PREFERENCES }),
    }),
    [preferences],
  );

  return (
    <PreferencesContext.Provider value={value}>{children}</PreferencesContext.Provider>
  );
}

export function usePreferences(): PreferencesContextValue {
  return useContext(PreferencesContext);
}
