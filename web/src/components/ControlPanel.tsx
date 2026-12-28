import { useEffect, useId, useRef, useState } from "react";
import type { ChangeEvent } from "react";

import { parseNumericInput } from "../numeric";
import type {
  AnalyzeRequest,
  FrameConfigIn,
  LoadsIn,
  MaterialIn,
  SectionIn,
} from "../types";

interface ControlPanelProps {
  request: AnalyzeRequest;
  loading: boolean;
  showDeformed: boolean;
  onChange: (request: AnalyzeRequest) => void;
  onRun: () => void;
  onLoadDemo: () => void;
  onToggleDeformed: (show: boolean) => void;
}

interface NumericFieldProps {
  label: string;
  value: number;
  onCommit: (value: number) => void;
  min?: number;
  max?: number;
  step?: number;
  className?: string;
}

function NumericField({
  label,
  value,
  onCommit,
  min,
  max,
  step = 0.1,
  className,
}: NumericFieldProps) {
  const [raw, setRaw] = useState(() => String(value));
  const [invalid, setInvalid] = useState(false);
  const focusedRef = useRef(false);
  const errorId = useId();

  useEffect(() => {
    if (!focusedRef.current) {
      setRaw(String(value));
      setInvalid(false);
    }
  }, [value]);

  const handleChange = (event: ChangeEvent<HTMLInputElement>) => {
    const next = event.target.value;
    setRaw(next);
    const result = parseNumericInput(next, min, max);
    setInvalid(!result.valid);
    if (result.valid && result.value !== null) {
      onCommit(result.value);
    }
  };

  const handleBlur = () => {
    focusedRef.current = false;
    // Tampilkan nilai yang benar-benar tersimpan, termasuk hasil pembulatan
    // atau nilai valid terakhir bila input sebelumnya tidak valid.
    setRaw(String(value));
    setInvalid(false);
  };

  const classes = [className, invalid ? "field-invalid" : ""]
    .filter(Boolean)
    .join(" ");

  return (
    <label className={classes}>
      <span>{label}</span>
      <input
        type="number"
        min={min}
        max={max}
        step={step}
        value={raw}
        aria-invalid={invalid}
        aria-describedby={invalid ? errorId : undefined}
        onFocus={() => {
          focusedRef.current = true;
        }}
        onChange={handleChange}
        onBlur={handleBlur}
      />
      {invalid && (
        <small id={errorId} className="field-error">
          Masukkan angka valid sesuai rentang.
        </small>
      )}
    </label>
  );
}

export default function ControlPanel({
  request,
  loading,
  showDeformed,
  onChange,
  onRun,
  onLoadDemo,
  onToggleDeformed,
}: ControlPanelProps) {
  const updateConfig = (patch: Partial<FrameConfigIn>) => {
    onChange({ ...request, config: { ...request.config, ...patch } });
  };
  const updateMaterial = (patch: Partial<MaterialIn>) => {
    onChange({ ...request, material: { ...request.material, ...patch } });
  };
  const updateSection = (patch: Partial<SectionIn>) => {
    onChange({ ...request, section: { ...request.section, ...patch } });
  };
  const updateLoads = (patch: Partial<LoadsIn>) => {
    onChange({ ...request, loads: { ...request.loads, ...patch } });
  };

  return (
    <div className="panel control-panel" role="group" aria-label="Parameter model">
      <div className="panel-heading">
        <p className="eyebrow">Model</p>
        <h2>Parameter rangka</h2>
      </div>

      <fieldset className="control-group">
        <legend>Geometri</legend>
        <div className="control-grid">
          <NumericField
            label="Bentang X"
            value={request.config.n_bays_x}
            min={1}
            max={10}
            step={1}
            onCommit={(value) => updateConfig({ n_bays_x: Math.round(value) })}
          />
          <NumericField
            label="Bentang Z"
            value={request.config.n_bays_z}
            min={1}
            max={10}
            step={1}
            onCommit={(value) => updateConfig({ n_bays_z: Math.round(value) })}
          />
          <NumericField
            label="Lantai"
            value={request.config.n_stories}
            min={1}
            max={10}
            step={1}
            onCommit={(value) => updateConfig({ n_stories: Math.round(value) })}
          />
          <NumericField
            label="Lebar X (m)"
            value={request.config.bay_width_x}
            min={0.1}
            max={100}
            step={0.1}
            onCommit={(value) => updateConfig({ bay_width_x: value })}
          />
          <NumericField
            label="Lebar Z (m)"
            value={request.config.bay_width_z}
            min={0.1}
            max={100}
            step={0.1}
            onCommit={(value) => updateConfig({ bay_width_z: value })}
          />
          <NumericField
            label="Tinggi lantai (m)"
            value={request.config.story_height}
            min={0.1}
            max={20}
            step={0.1}
            onCommit={(value) => updateConfig({ story_height: value })}
          />
          <label className="control-span">
            <span>Tumpuan</span>
            <select
              value={request.config.support_type}
              onChange={(event) =>
                updateConfig({
                  support_type:
                    event.target.value === "pinned" ? "pinned" : "fixed",
                })
              }
            >
              <option value="fixed">Jepit (fixed)</option>
              <option value="pinned">Sendi (pinned)</option>
            </select>
          </label>
        </div>
      </fieldset>

      <fieldset className="control-group">
        <legend>Penampang &amp; material</legend>
        <div className="control-grid">
          <NumericField
            label="Lebar b (m)"
            value={request.section.width}
            min={0.01}
            max={10}
            step={0.01}
            onCommit={(value) => updateSection({ width: value })}
          />
          <NumericField
            label="Tinggi h (m)"
            value={request.section.depth}
            min={0.01}
            max={10}
            step={0.01}
            onCommit={(value) => updateSection({ depth: value })}
          />
          <NumericField
            label="E (GPa)"
            value={request.material.elastic_modulus / 1e9}
            min={0.1}
            step={1}
            onCommit={(value) =>
              updateMaterial({ elastic_modulus: value * 1e9 })
            }
          />
          <NumericField
            label="Poisson ν"
            value={request.material.poisson_ratio}
            min={-0.99}
            max={0.49}
            step={0.01}
            onCommit={(value) => updateMaterial({ poisson_ratio: value })}
          />
          <NumericField
            label="Massa jenis ρ (kg/m³)"
            value={request.material.density}
            min={1}
            step={10}
            className="control-span"
            onCommit={(value) => updateMaterial({ density: value })}
          />
        </div>
      </fieldset>

      <fieldset className="control-group">
        <legend>Beban</legend>
        <div className="control-grid">
          <NumericField
            label="Gravitasi per node lantai (kN)"
            value={request.loads.gravity_per_floor_node / 1000}
            min={0}
            step={1}
            className="control-span"
            onCommit={(value) =>
              updateLoads({ gravity_per_floor_node: value * 1000 })
            }
          />
          <NumericField
            label="Lateral di atap (kN)"
            value={request.loads.lateral_top / 1000}
            min={0}
            step={1}
            className="control-span"
            onCommit={(value) => updateLoads({ lateral_top: value * 1000 })}
          />
          <label className="control-span">
            <span>Arah lateral</span>
            <select
              value={request.loads.lateral_direction}
              onChange={(event) =>
                updateLoads({
                  lateral_direction: event.target.value === "Z" ? "Z" : "X",
                })
              }
            >
              <option value="X">Arah X</option>
              <option value="Z">Arah Z</option>
            </select>
          </label>
        </div>
      </fieldset>

      <p className="control-note">
        <strong>PERLU VERIFIKASI:</strong> angka contoh bukan rekomendasi
        desain. Hitung beban dari SNI 1727/SNI 1726 dan material dari
        sertifikat proyek nyata.
      </p>

      <div className="control-actions">
        <button type="button" onClick={onRun} disabled={loading}>
          {loading ? "Menghitung…" : "Jalankan analisis"}
        </button>
        <button
          type="button"
          className="button-secondary"
          onClick={onLoadDemo}
          disabled={loading}
        >
          Muat contoh
        </button>
      </div>

      <label className="toggle-row">
        <input
          type="checkbox"
          checked={showDeformed}
          onChange={(event) => onToggleDeformed(event.target.checked)}
        />
        <span>Tampilkan bentuk terdeformasi</span>
      </label>
    </div>
  );
}
