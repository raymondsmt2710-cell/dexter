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

function toNumber(value: string): number {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

function toInteger(value: string): number {
  return Math.round(toNumber(value));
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
    <aside className="panel control-panel" aria-label="Parameter model">
      <div className="panel-heading">
        <p className="eyebrow">Model</p>
        <h2>Parameter rangka</h2>
      </div>

      <fieldset className="control-group">
        <legend>Geometri</legend>
        <div className="control-grid">
          <label>
            <span>Bentang X</span>
            <input
              type="number"
              min={1}
              max={10}
              step={1}
              value={request.config.n_bays_x}
              onChange={(event) =>
                updateConfig({ n_bays_x: toInteger(event.target.value) })
              }
            />
          </label>
          <label>
            <span>Bentang Z</span>
            <input
              type="number"
              min={1}
              max={10}
              step={1}
              value={request.config.n_bays_z}
              onChange={(event) =>
                updateConfig({ n_bays_z: toInteger(event.target.value) })
              }
            />
          </label>
          <label>
            <span>Lantai</span>
            <input
              type="number"
              min={1}
              max={10}
              step={1}
              value={request.config.n_stories}
              onChange={(event) =>
                updateConfig({ n_stories: toInteger(event.target.value) })
              }
            />
          </label>
          <label>
            <span>Lebar X (m)</span>
            <input
              type="number"
              min={0.1}
              step={0.1}
              value={request.config.bay_width_x}
              onChange={(event) =>
                updateConfig({ bay_width_x: toNumber(event.target.value) })
              }
            />
          </label>
          <label>
            <span>Lebar Z (m)</span>
            <input
              type="number"
              min={0.1}
              step={0.1}
              value={request.config.bay_width_z}
              onChange={(event) =>
                updateConfig({ bay_width_z: toNumber(event.target.value) })
              }
            />
          </label>
          <label>
            <span>Tinggi lantai (m)</span>
            <input
              type="number"
              min={0.1}
              step={0.1}
              value={request.config.story_height}
              onChange={(event) =>
                updateConfig({ story_height: toNumber(event.target.value) })
              }
            />
          </label>
          <label className="control-span">
            <span>Tumpuan</span>
            <select
              value={request.config.support_type}
              onChange={(event) =>
                updateConfig({
                  support_type: event.target.value === "pinned" ? "pinned" : "fixed",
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
          <label>
            <span>Lebar b (m)</span>
            <input
              type="number"
              min={0.01}
              step={0.01}
              value={request.section.width}
              onChange={(event) =>
                updateSection({ width: toNumber(event.target.value) })
              }
            />
          </label>
          <label>
            <span>Tinggi h (m)</span>
            <input
              type="number"
              min={0.01}
              step={0.01}
              value={request.section.depth}
              onChange={(event) =>
                updateSection({ depth: toNumber(event.target.value) })
              }
            />
          </label>
          <label>
            <span>E (GPa)</span>
            <input
              type="number"
              min={0.1}
              step={1}
              value={request.material.elastic_modulus / 1e9}
              onChange={(event) =>
                updateMaterial({
                  elastic_modulus: toNumber(event.target.value) * 1e9,
                })
              }
            />
          </label>
          <label>
            <span>Poisson ν</span>
            <input
              type="number"
              min={-0.99}
              max={0.49}
              step={0.01}
              value={request.material.poisson_ratio}
              onChange={(event) =>
                updateMaterial({ poisson_ratio: toNumber(event.target.value) })
              }
            />
          </label>
          <label className="control-span">
            <span>Massa jenis ρ (kg/m³)</span>
            <input
              type="number"
              min={1}
              step={10}
              value={request.material.density}
              onChange={(event) =>
                updateMaterial({ density: toNumber(event.target.value) })
              }
            />
          </label>
        </div>
      </fieldset>

      <fieldset className="control-group">
        <legend>Beban</legend>
        <div className="control-grid">
          <label className="control-span">
            <span>Gravitasi per node lantai (kN)</span>
            <input
              type="number"
              min={0}
              step={1}
              value={request.loads.gravity_per_floor_node / 1000}
              onChange={(event) =>
                updateLoads({
                  gravity_per_floor_node: toNumber(event.target.value) * 1000,
                })
              }
            />
          </label>
          <label className="control-span">
            <span>Lateral di atap (kN)</span>
            <input
              type="number"
              min={0}
              step={1}
              value={request.loads.lateral_top / 1000}
              onChange={(event) =>
                updateLoads({ lateral_top: toNumber(event.target.value) * 1000 })
              }
            />
          </label>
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
    </aside>
  );
}
