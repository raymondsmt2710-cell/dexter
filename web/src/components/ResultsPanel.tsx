import type { AnalysisOut } from "../types";

interface ResultsPanelProps {
  result: AnalysisOut;
}

function mm(value: number): string {
  return (value * 1000).toFixed(3);
}

function kn(value: number): string {
  return (value / 1000).toFixed(2);
}

function knm(value: number): string {
  return (value / 1000).toFixed(2);
}

export default function ResultsPanel({ result }: ResultsPanelProps) {
  const { summary } = result;
  const topLevel = Math.max(...result.model.nodes.map((node) => node.y));
  const nodeYByTag = new Map(result.model.nodes.map((node) => [node.tag, node.y]));
  const topDisplacements = result.displacements.filter(
    (item) => Math.abs((nodeYByTag.get(item.tag) ?? 0) - topLevel) < 1e-6,
  );

  const cards = [
    {
      label: "Perpindahan maksimum",
      value: `${mm(summary.max_displacement)} mm`,
      hint: `node ${summary.max_displacement_node}`,
    },
    {
      label: "Atap UX",
      value: `${mm(summary.top_ux)} mm`,
      hint: `node ${summary.top_node_tag}`,
    },
    {
      label: "Atap UY",
      value: `${mm(summary.top_uy)} mm`,
      hint: "vertikal",
    },
    {
      label: "Atap UZ",
      value: `${mm(summary.top_uz)} mm`,
      hint: "horizontal Z",
    },
    {
      label: "Reaksi ΣFX",
      value: `${kn(summary.total_fx)} kN`,
      hint: "dasar",
    },
    {
      label: "Reaksi ΣFY",
      value: `${kn(summary.total_fy)} kN`,
      hint: "dasar",
    },
    {
      label: "Reaksi ΣFZ",
      value: `${kn(summary.total_fz)} kN`,
      hint: "dasar",
    },
    {
      label: "Waktu analisis",
      value: `${result.elapsed_ms.toFixed(1)} ms`,
      hint: result.solver,
    },
  ];

  return (
    <section className="results-section" aria-label="Hasil analisis">
      <div className="results-heading">
        <div>
          <p className="eyebrow">Hasil</p>
          <h2>Ringkasan elastis linier</h2>
        </div>
        <p className="results-meta">
          {summary.node_count} node · {summary.element_count} elemen ·{" "}
          {summary.story_count} lantai · tinggi {summary.height.toFixed(2)} m
        </p>
      </div>

      <div className="summary-grid">
        {cards.map((card) => (
          <article className="summary-card" key={card.label}>
            <p className="summary-label">{card.label}</p>
            <p className="summary-value">{card.value}</p>
            <p className="summary-hint">{card.hint}</p>
          </article>
        ))}
      </div>

      <div className="table-grid">
        <div className="table-card">
          <h3>Perpindahan node atap (mm)</h3>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Node</th>
                  <th>UX</th>
                  <th>UY</th>
                  <th>UZ</th>
                  <th>RX (rad)</th>
                  <th>RY (rad)</th>
                  <th>RZ (rad)</th>
                </tr>
              </thead>
              <tbody>
                {topDisplacements.map((item) => (
                  <tr key={item.tag}>
                    <td>{item.tag}</td>
                    <td>{mm(item.ux)}</td>
                    <td>{mm(item.uy)}</td>
                    <td>{mm(item.uz)}</td>
                    <td>{item.rx.toExponential(2)}</td>
                    <td>{item.ry.toExponential(2)}</td>
                    <td>{item.rz.toExponential(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="table-card">
          <h3>Reaksi tumpuan</h3>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Node</th>
                  <th>FX (kN)</th>
                  <th>FY (kN)</th>
                  <th>FZ (kN)</th>
                  <th>MX (kN·m)</th>
                  <th>MY (kN·m)</th>
                  <th>MZ (kN·m)</th>
                </tr>
              </thead>
              <tbody>
                {result.reactions.map((item) => (
                  <tr key={item.tag}>
                    <td>{item.tag}</td>
                    <td>{kn(item.fx)}</td>
                    <td>{kn(item.fy)}</td>
                    <td>{kn(item.fz)}</td>
                    <td>{knm(item.mx)}</td>
                    <td>{knm(item.my)}</td>
                    <td>{knm(item.mz)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="notes-card">
        <h3>Catatan</h3>
        <ul>
          {result.notes.map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
      </div>

      <p className="disclaimer">{result.disclaimer}</p>
    </section>
  );
}
