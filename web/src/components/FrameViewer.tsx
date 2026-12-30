import {
  useEffect,
  useId,
  useRef,
  useState,
  type PointerEvent as ReactPointerEvent,
  type RefObject,
} from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

import type {
  DisplacementOut,
  ElementOut,
  LoadsIn,
  ModelOut,
  NodeOut,
  ReactionOut,
} from "../types";

type DisplayMode = "model" | "beban" | "reaksi";

interface FrameViewerProps {
  model: ModelOut | null;
  displacements: DisplacementOut[];
  reactions?: ReactionOut[];
  loads?: LoadsIn;
  showDeformed: boolean;
  scaleFactor: number;
  highlightNode?: number | null;
}

interface ViewerWorld {
  model: ModelOut;
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  renderer: THREE.WebGLRenderer;
  controls: OrbitControls;
  nodeByTag: Map<number, NodeOut>;
  displacementByTag: Map<number, DisplacementOut>;
  diagonal: number;
  baseY: number;
  topY: number;
  deformedGroup: THREE.Group;
  highlightGroup: THREE.Group;
  labelGroup: THREE.Group;
  loadGroup: THREE.Group;
  reactionGroup: THREE.Group;
  render: () => void;
}

interface FallbackProps {
  model: ModelOut;
  displacements: DisplacementOut[];
  reactions: ReactionOut[];
  loads?: LoadsIn;
  showDeformed: boolean;
  scaleFactor: number;
  playT: number;
  highlightNode: number | null;
  webglTidakTersedia: boolean;
  displayMode: DisplayMode;
  showLabels: boolean;
  svgRef: RefObject<SVGSVGElement | null>;
}

const COLOR_PAPER = 0xf7f8f6;
const COLOR_COLUMN = 0x1f5aa6;
const COLOR_BEAM = 0x46535f;
const COLOR_DEFORMED = 0xb07a00;
const COLOR_POINT = 0x17212b;
const COLOR_HIGHLIGHT = 0xc23b32;
const COLOR_LOAD = 0x9a3412;
const COLOR_REACTION = 0x166534;

const KEYBOARD_HELP =
  "Gunakan tombol panah untuk memutar, tombol plus dan minus untuk zoom.";

function prefersReducedMotion(): boolean {
  if (typeof window === "undefined") {
    return false;
  }
  const attr = document.documentElement.getAttribute("data-reduce-motion");
  if (attr === "true") {
    return true;
  }
  return (
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

function downloadBlob(blob: Blob, filename: string): void {
  if (typeof document === "undefined") {
    return;
  }
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

function createLines(
  positions: number[],
  color: number,
  opacity: number,
): THREE.LineSegments {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  const material = new THREE.LineBasicMaterial({
    color,
    transparent: opacity < 1,
    opacity,
  });
  return new THREE.LineSegments(geometry, material);
}

function disposeObject(object: THREE.Object3D): void {
  if (
    object instanceof THREE.Line ||
    object instanceof THREE.Points ||
    object instanceof THREE.Mesh ||
    object instanceof THREE.Sprite
  ) {
    object.geometry?.dispose();
    const material = object.material;
    if (Array.isArray(material)) {
      material.forEach((item) => {
        if ("map" in item && item.map instanceof THREE.Texture) {
          item.map.dispose();
        }
        item.dispose();
      });
    } else if (material) {
      if (material instanceof THREE.SpriteMaterial && material.map) {
        material.map.dispose();
      }
      material.dispose();
    }
  }
}

function clearGroup(group: THREE.Group): void {
  for (const child of [...group.children]) {
    group.remove(child);
    child.traverse(disposeObject);
  }
}

function elementPositions(
  model: ModelOut,
  nodeByTag: Map<number, NodeOut>,
  displacementByTag: Map<number, DisplacementOut> | null,
  scaleFactor: number,
): { columns: number[]; beams: number[] } {
  const columns: number[] = [];
  const beams: number[] = [];
  for (const element of model.elements) {
    const a = nodeByTag.get(element.node_i);
    const b = nodeByTag.get(element.node_j);
    if (!a || !b) {
      continue;
    }
    const da = displacementByTag?.get(a.tag);
    const db = displacementByTag?.get(b.tag);
    const target = element.element_type === "column" ? columns : beams;
    target.push(
      a.x + (da?.ux ?? 0) * scaleFactor,
      a.y + (da?.uy ?? 0) * scaleFactor,
      a.z + (da?.uz ?? 0) * scaleFactor,
      b.x + (db?.ux ?? 0) * scaleFactor,
      b.y + (db?.uy ?? 0) * scaleFactor,
      b.z + (db?.uz ?? 0) * scaleFactor,
    );
  }
  return { columns, beams };
}

function buildDeformedObjects(world: ViewerWorld, scaleFactor: number): void {
  clearGroup(world.deformedGroup);
  const { columns, beams } = elementPositions(
    world.model,
    world.nodeByTag,
    world.displacementByTag,
    scaleFactor,
  );
  if (columns.length > 0) {
    world.deformedGroup.add(createLines(columns, COLOR_DEFORMED, 0.95));
  }
  if (beams.length > 0) {
    world.deformedGroup.add(createLines(beams, COLOR_DEFORMED, 0.95));
  }
  const deformedPoints = world.model.nodes.map((node) => {
    const displacement = world.displacementByTag.get(node.tag);
    return new THREE.Vector3(
      node.x + (displacement?.ux ?? 0) * scaleFactor,
      node.y + (displacement?.uy ?? 0) * scaleFactor,
      node.z + (displacement?.uz ?? 0) * scaleFactor,
    );
  });
  if (deformedPoints.length > 0) {
    const geometry = new THREE.BufferGeometry().setFromPoints(deformedPoints);
    const material = new THREE.PointsMaterial({
      color: COLOR_DEFORMED,
      size: Math.max(world.diagonal * 0.011, 0.07),
      sizeAttenuation: true,
    });
    world.deformedGroup.add(new THREE.Points(geometry, material));
  }
}

function buildHighlightMarker(
  world: ViewerWorld,
  highlightNode: number | null,
  showDeformed: boolean,
  scaleFactor: number,
): void {
  clearGroup(world.highlightGroup);
  if (highlightNode === null) {
    return;
  }
  const node = world.nodeByTag.get(highlightNode);
  if (!node) {
    return;
  }
  const displacement = showDeformed
    ? world.displacementByTag.get(highlightNode)
    : undefined;
  const marker = new THREE.Mesh(
    new THREE.SphereGeometry(Math.max(world.diagonal * 0.032, 0.12), 20, 16),
    new THREE.MeshBasicMaterial({ color: COLOR_HIGHLIGHT }),
  );
  marker.position.set(
    node.x + (displacement?.ux ?? 0) * scaleFactor,
    node.y + (displacement?.uy ?? 0) * scaleFactor,
    node.z + (displacement?.uz ?? 0) * scaleFactor,
  );
  marker.name = `highlight-node-${highlightNode}`;
  world.highlightGroup.add(marker);
}

function makeLabelSprite(text: string, diagonal: number): THREE.Sprite | null {
  if (typeof document === "undefined") {
    return null;
  }
  const canvas = document.createElement("canvas");
  canvas.width = 128;
  canvas.height = 64;
  const context = canvas.getContext("2d");
  if (!context) {
    return null;
  }
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.fillStyle = "rgba(255,255,255,0.82)";
  context.fillRect(0, 8, 128, 48);
  context.font = "bold 34px sans-serif";
  context.fillStyle = "#17212b";
  context.textAlign = "center";
  context.textBaseline = "middle";
  context.fillText(text, 64, 33);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const material = new THREE.SpriteMaterial({
    map: texture,
    transparent: true,
    depthTest: false,
  });
  const sprite = new THREE.Sprite(material);
  const size = Math.max(diagonal * 0.055, 0.35);
  sprite.scale.set(size, size * 0.5, 1);
  sprite.renderOrder = 10;
  return sprite;
}

function buildLabelObjects(world: ViewerWorld): void {
  clearGroup(world.labelGroup);
  for (const node of world.model.nodes) {
    const sprite = makeLabelSprite(String(node.tag), world.diagonal);
    if (!sprite) {
      continue;
    }
    sprite.position.set(node.x, node.y, node.z);
    world.labelGroup.add(sprite);
  }
}

function buildLoadObjects(
  world: ViewerWorld,
  loads: LoadsIn | undefined,
  displayMode: DisplayMode,
): void {
  clearGroup(world.loadGroup);
  if (displayMode !== "beban" || !loads) {
    return;
  }
  const length = Math.max(world.diagonal * 0.12, 0.35);
  const headLength = length * 0.32;
  const headWidth = length * 0.18;
  const elevated = world.model.nodes.filter(
    (node) => node.y > world.baseY + 1.0e-6,
  );
  if (loads.gravity_per_floor_node > 0) {
    for (const node of elevated) {
      const origin = new THREE.Vector3(node.x, node.y + length, node.z);
      const arrow = new THREE.ArrowHelper(
        new THREE.Vector3(0, -1, 0),
        origin,
        length,
        COLOR_LOAD,
        headLength,
        headWidth,
      );
      world.loadGroup.add(arrow);
    }
  }
  if (loads.lateral_top > 0) {
    const topNode = world.model.nodes.find(
      (node) => Math.abs(node.y - world.topY) < 1.0e-6,
    );
    if (topNode) {
      const direction =
        loads.lateral_direction === "Z"
          ? new THREE.Vector3(0, 0, 1)
          : new THREE.Vector3(1, 0, 0);
      const origin = new THREE.Vector3(topNode.x, topNode.y, topNode.z).addScaledVector(
        direction,
        -length,
      );
      const arrow = new THREE.ArrowHelper(
        direction,
        origin,
        length,
        COLOR_LOAD,
        headLength,
        headWidth,
      );
      world.loadGroup.add(arrow);
    }
  }
}

function buildReactionObjects(
  world: ViewerWorld,
  reactions: ReactionOut[],
  displayMode: DisplayMode,
  showDeformed: boolean,
  scaleFactor: number,
): void {
  clearGroup(world.reactionGroup);
  if (displayMode !== "reaksi" || reactions.length === 0) {
    return;
  }
  const magnitudes = reactions.map((item) =>
    Math.hypot(item.fx, item.fy, item.fz),
  );
  const maxMag = Math.max(...magnitudes, 1e-9);
  const maxLength = Math.max(world.diagonal * 0.18, 0.45);
  for (const reaction of reactions) {
    const magnitude = Math.hypot(reaction.fx, reaction.fy, reaction.fz);
    if (magnitude <= 1e-9) {
      continue;
    }
    const node = world.nodeByTag.get(reaction.tag);
    if (!node) {
      continue;
    }
    const displacement = showDeformed
      ? world.displacementByTag.get(reaction.tag)
      : undefined;
    const origin = new THREE.Vector3(
      node.x + (displacement?.ux ?? 0) * scaleFactor,
      node.y + (displacement?.uy ?? 0) * scaleFactor,
      node.z + (displacement?.uz ?? 0) * scaleFactor,
    );
    const direction = new THREE.Vector3(
      reaction.fx,
      reaction.fy,
      reaction.fz,
    ).normalize();
    const length = Math.max((magnitude / maxMag) * maxLength, maxLength * 0.25);
    const arrow = new THREE.ArrowHelper(
      direction,
      origin,
      length,
      COLOR_REACTION,
      length * 0.3,
      length * 0.16,
    );
    world.reactionGroup.add(arrow);
  }
}

/** Proyeksi 2D sederhana (bidang X-Y) dengan zoom, geser, label, beban, dan reaksi. */
function FrameFallback2D({
  model,
  displacements,
  reactions,
  loads,
  showDeformed,
  scaleFactor,
  playT,
  highlightNode,
  webglTidakTersedia,
  displayMode,
  showLabels,
  svgRef,
}: FallbackProps) {
  const nodes = model.nodes;
  const width = 600;
  const height = 360;
  const pad = 44;
  const xs = nodes.map((node) => node.x);
  const ys = nodes.map((node) => node.y);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  const spanX = Math.max(maxX - minX, 0.001);
  const spanY = Math.max(maxY - minY, 0.001);
  const scale = Math.min((width - pad * 2) / spanX, (height - pad * 2) / spanY);
  const offsetX = (width - spanX * scale) / 2;
  const offsetY = (height - spanY * scale) / 2;
  const project = (x: number, y: number) => ({
    x: offsetX + (x - minX) * scale,
    y: height - offsetY - (y - minY) * scale,
  });
  const nodeByTag = new Map(nodes.map((node) => [node.tag, node]));
  const displacementByTag = new Map(displacements.map((item) => [item.tag, item]));
  const reactionByTag = new Map(reactions.map((item) => [item.tag, item]));
  const effectiveScale = scaleFactor * playT;

  const [view, setView] = useState({ scale: 1, tx: 0, ty: 0 });
  const [panning, setPanning] = useState(false);
  const dragRef = useRef<{ x: number; y: number; tx: number; ty: number } | null>(
    null,
  );

  const highlight = (() => {
    if (highlightNode === null) {
      return null;
    }
    const node = nodeByTag.get(highlightNode);
    if (!node) {
      return null;
    }
    const displacement = showDeformed
      ? displacementByTag.get(highlightNode)
      : undefined;
    return project(
      node.x + (displacement?.ux ?? 0) * effectiveScale,
      node.y + (displacement?.uy ?? 0) * effectiveScale,
    );
  })();

  const clampScale = (value: number) => Math.min(5, Math.max(0.5, value));
  const zoomBy = (factor: number) =>
    setView((current) => ({ ...current, scale: clampScale(current.scale * factor) }));

  const handleWheel = (event: React.WheelEvent<SVGSVGElement>) => {
    event.preventDefault();
    zoomBy(event.deltaY < 0 ? 1.12 : 0.9);
  };

  const handlePointerDown = (event: ReactPointerEvent<SVGSVGElement>) => {
    event.currentTarget.setPointerCapture?.(event.pointerId);
    dragRef.current = { x: event.clientX, y: event.clientY, tx: view.tx, ty: view.ty };
    setPanning(true);
  };

  const handlePointerMove = (event: ReactPointerEvent<SVGSVGElement>) => {
    const drag = dragRef.current;
    if (!drag) {
      return;
    }
    const rect = event.currentTarget.getBoundingClientRect();
    const ratio = rect.width > 0 ? width / rect.width : 1;
    setView((current) => ({
      ...current,
      tx: drag.tx + (event.clientX - drag.x) * ratio,
      ty: drag.ty + (event.clientY - drag.y) * ratio,
    }));
  };

  const handlePointerUp = (event: ReactPointerEvent<SVGSVGElement>) => {
    event.currentTarget.releasePointerCapture?.(event.pointerId);
    dragRef.current = null;
    setPanning(false);
  };

  const maxReaction = Math.max(
    ...reactions.map((item) => Math.hypot(item.fx, item.fy, item.fz)),
    1e-9,
  );
  const elevated = nodes.filter((node) => node.y > minY + 1.0e-6);
  const topNode = nodes.find((node) => Math.abs(node.y - maxY) < 1.0e-6);
  const lateralPx = 24;

  return (
    <div className={`viewer-fallback${panning ? " is-panning" : ""}`}>
      <div className="viewer-2d-controls">
        <button
          type="button"
          className="dexter-button-tertiary"
          aria-label="Perbesar tampilan 2D"
          onClick={() => zoomBy(1.2)}
        >
          Perbesar
        </button>
        <button
          type="button"
          className="dexter-button-tertiary"
          aria-label="Perkecil tampilan 2D"
          onClick={() => zoomBy(0.85)}
        >
          Perkecil
        </button>
        <button
          type="button"
          className="dexter-button-tertiary"
          aria-label="Kembalikan tampilan 2D"
          onClick={() => setView({ scale: 1, tx: 0, ty: 0 })}
        >
          Reset tampilan
        </button>
        <span className="dexter-fieldset-note">
          Zoom {Math.round(view.scale * 100)}% · seret untuk menggeser
        </span>
      </div>
      <div
        role="img"
        aria-label={`Tampilan 2D rangka dengan ${nodes.length} node${
          webglTidakTersedia ? ". WebGL tidak tersedia." : "."
        }`}
        className={`viewer-2d-host${panning ? " is-panning" : ""}`}
      >
        <svg
          ref={svgRef}
          className="viewer-fallback-svg"
          viewBox={`0 0 ${width} ${height}`}
          aria-hidden="true"
          onWheel={handleWheel}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
        >
          <defs>
            <marker
              id="viewer-arrow-load"
              markerWidth="8"
              markerHeight="8"
              refX="6"
              refY="4"
              orient="auto"
            >
              <path d="M0,0 L8,4 L0,8 Z" fill="#9a3412" />
            </marker>
            <marker
              id="viewer-arrow-reaction"
              markerWidth="8"
              markerHeight="8"
              refX="6"
              refY="4"
              orient="auto"
            >
              <path d="M0,0 L8,4 L0,8 Z" fill="#166534" />
            </marker>
          </defs>
          <rect x="0" y="0" width={width} height={height} fill="#f7f8f6" />
          <g transform={`translate(${view.tx} ${view.ty}) scale(${view.scale})`}>
            {model.elements.map((element: ElementOut) => {
              const a = nodeByTag.get(element.node_i);
              const b = nodeByTag.get(element.node_j);
              if (!a || !b) {
                return null;
              }
              const p1 = project(a.x, a.y);
              const p2 = project(b.x, b.y);
              return (
                <line
                  key={`base-${element.tag}`}
                  x1={p1.x}
                  y1={p1.y}
                  x2={p2.x}
                  y2={p2.y}
                  stroke={element.element_type === "column" ? "#1f5aa6" : "#46535f"}
                  strokeWidth="1.5"
                  opacity="0.8"
                />
              );
            })}
            {showDeformed &&
              model.elements.map((element) => {
                const a = nodeByTag.get(element.node_i);
                const b = nodeByTag.get(element.node_j);
                if (!a || !b) {
                  return null;
                }
                const da = displacementByTag.get(a.tag);
                const db = displacementByTag.get(b.tag);
                const p1 = project(
                  a.x + (da?.ux ?? 0) * effectiveScale,
                  a.y + (da?.uy ?? 0) * effectiveScale,
                );
                const p2 = project(
                  b.x + (db?.ux ?? 0) * effectiveScale,
                  b.y + (db?.uy ?? 0) * effectiveScale,
                );
                return (
                  <line
                    key={`def-${element.tag}`}
                    x1={p1.x}
                    y1={p1.y}
                    x2={p2.x}
                    y2={p2.y}
                    stroke="#b07a00"
                    strokeWidth="1.5"
                  />
                );
              })}
            {showLabels &&
              nodes.map((node) => {
                const point = project(node.x, node.y);
                return (
                  <text
                    key={`label-${node.tag}`}
                    x={point.x + 4}
                    y={point.y - 4}
                    fontSize="9"
                    fill="#17212b"
                  >
                    N{node.tag}
                  </text>
                );
              })}
            {displayMode === "beban" && loads && (
              <g data-layer="beban">
                {loads.gravity_per_floor_node > 0 &&
                  elevated.map((node) => {
                    const p = project(node.x, node.y);
                    return (
                      <line
                        key={`g-${node.tag}`}
                        x1={p.x}
                        y1={p.y - 18}
                        x2={p.x}
                        y2={p.y - 2}
                        stroke="#9a3412"
                        strokeWidth="1.5"
                        markerEnd="url(#viewer-arrow-load)"
                      />
                    );
                  })}
                {loads.lateral_top > 0 && topNode && (() => {
                  const p = project(topNode.x, topNode.y);
                  return loads.lateral_direction === "Z" ? (
                    <circle cx={p.x} cy={p.y} r="4" fill="none" stroke="#9a3412" strokeWidth="2" />
                  ) : (
                    <line
                      x1={p.x - lateralPx}
                      y1={p.y}
                      x2={p.x - 2}
                      y2={p.y}
                      stroke="#9a3412"
                      strokeWidth="1.5"
                      markerEnd="url(#viewer-arrow-load)"
                    />
                  );
                })()}
              </g>
            )}
            {displayMode === "reaksi" &&
              reactions.map((reaction) => {
                const node = nodeByTag.get(reaction.tag);
                if (!node) {
                  return null;
                }
                const p = project(node.x, node.y);
                const magnitude = Math.hypot(reaction.fx, reaction.fy, reaction.fz);
                if (magnitude <= 1e-9) {
                  return (
                    <circle
                      key={`reaction-${reaction.tag}`}
                      cx={p.x}
                      cy={p.y}
                      r="4"
                      fill="#166534"
                    />
                  );
                }
                const length = 14 + (magnitude / maxReaction) * 18;
                const dx = (reaction.fx / magnitude) * length;
                const dy = (-reaction.fy / magnitude) * length;
                return (
                  <line
                    key={`reaction-${reaction.tag}`}
                    x1={p.x}
                    y1={p.y}
                    x2={p.x + dx}
                    y2={p.y + dy}
                    stroke="#166534"
                    strokeWidth="1.8"
                    markerEnd="url(#viewer-arrow-reaction)"
                  />
                );
              })}
            {(() => {
              if (displayMode !== "reaksi") {
                return null;
              }
              const damped = reactionByTag.size;
              return damped > 0 ? (
                <text x="12" y="20" fontSize="10" fill="#166534">
                  {damped} tumpuan · panah = reaksi translasi
                </text>
              ) : null;
            })()}
            {highlight && (
              <circle
                cx={highlight.x}
                cy={highlight.y}
                r="7"
                fill="#c23b32"
                stroke="#ffffff"
                strokeWidth="2"
              />
            )}
          </g>
        </svg>
      </div>
      {webglTidakTersedia && (
        <p className="viewer-fallback-note">
          WebGL tidak tersedia di perangkat ini. Menampilkan proyeksi 2D rangka
          (bidang X–Y) yang dapat di-zoom dan digeser.
        </p>
      )}
    </div>
  );
}

export default function FrameViewer({
  model,
  displacements,
  reactions = [],
  loads,
  showDeformed,
  scaleFactor,
  highlightNode = null,
}: FrameViewerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const worldRef = useRef<ViewerWorld | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const hintId = useId();
  const [webglError, setWebglError] = useState(false);
  const [manual2d, setManual2d] = useState(false);
  const [displayMode, setDisplayMode] = useState<DisplayMode>("model");
  const [showLabels, setShowLabels] = useState(false);
  const [playT, setPlayT] = useState(1);
  const [playing, setPlaying] = useState(false);
  const [exportMessage, setExportMessage] = useState<string | null>(null);
  const effectiveScale = scaleFactor * playT;

  // Siapkan WebGL sekali per model; perpindahan, bentuk terdeformasi, dan
  // sorotan node diperbarui di effect terpisah tanpa membuang konteks/kamera.
  useEffect(() => {
    if (manual2d) {
      return;
    }
    const container = containerRef.current;
    if (!container || !model || model.nodes.length === 0) {
      return;
    }

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    } catch {
      setWebglError(true);
      return;
    }
    setWebglError(false);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(COLOR_PAPER);

    const nodeByTag = new Map(model.nodes.map((node) => [node.tag, node]));
    const displacementByTag = new Map(displacements.map((item) => [item.tag, item]));
    const nodePositions = model.nodes.map(
      (node) => new THREE.Vector3(node.x, node.y, node.z),
    );
    const bounds = new THREE.Box3().setFromPoints(nodePositions);
    const size = bounds.getSize(new THREE.Vector3());
    const center = bounds.getCenter(new THREE.Vector3());
    const diagonal = Math.max(size.length(), 1.0);
    const baseY = Math.min(...model.nodes.map((node) => node.y));
    const topY = Math.max(...model.nodes.map((node) => node.y));

    const { columns, beams } = elementPositions(model, nodeByTag, null, scaleFactor);
    if (columns.length > 0) {
      scene.add(createLines(columns, COLOR_COLUMN, 0.9));
    }
    if (beams.length > 0) {
      scene.add(createLines(beams, COLOR_BEAM, 0.85));
    }

    const pointGeometry = new THREE.BufferGeometry().setFromPoints(nodePositions);
    const pointMaterial = new THREE.PointsMaterial({
      color: COLOR_POINT,
      size: Math.max(diagonal * 0.009, 0.06),
      sizeAttenuation: true,
    });
    scene.add(new THREE.Points(pointGeometry, pointMaterial));

    const deformedGroup = new THREE.Group();
    deformedGroup.name = "deformed";
    scene.add(deformedGroup);

    const highlightGroup = new THREE.Group();
    highlightGroup.name = "highlight";
    scene.add(highlightGroup);

    const labelGroup = new THREE.Group();
    labelGroup.name = "labels";
    scene.add(labelGroup);

    const loadGroup = new THREE.Group();
    loadGroup.name = "loads";
    scene.add(loadGroup);

    const reactionGroup = new THREE.Group();
    reactionGroup.name = "reactions";
    scene.add(reactionGroup);

    const gridSize = Math.max(size.x, size.z, 5.0) * 1.7;
    const grid = new THREE.GridHelper(gridSize, 10, 0x9aa79a, 0xd7ddd5);
    grid.position.y = baseY;
    scene.add(grid);

    const axesSize = Math.max(size.x, size.y, size.z, 2.0) * 0.35;
    const axes = new THREE.AxesHelper(axesSize);
    axes.position.set(0, baseY, 0);
    scene.add(axes);

    const camera = new THREE.PerspectiveCamera(50, 1, 0.01, 10000);
    camera.near = Math.max(diagonal / 1000, 0.001);
    camera.far = diagonal * 100;
    camera.position.copy(center).add(
      new THREE.Vector3(diagonal * 1.35, diagonal * 0.95, diagonal * 1.35),
    );
    camera.lookAt(center);

    const rendererPixelRatio = () =>
      Math.min(
        typeof window !== "undefined" ? window.devicePixelRatio || 1 : 1,
        (container.clientWidth || window.innerWidth) < 768 ? 1.5 : 2,
      );
    renderer.setPixelRatio(rendererPixelRatio());
    renderer.setSize(container.clientWidth || 1, container.clientHeight || 1, false);
    renderer.domElement.className = "viewer-canvas";
    renderer.domElement.tabIndex = 0;
    renderer.domElement.setAttribute("role", "img");
    renderer.domElement.setAttribute(
      "aria-label",
      `Model rangka 3D: ${model.nodes.length} node, ${model.elements.length} elemen. ${KEYBOARD_HELP}`,
    );
    renderer.domElement.setAttribute("aria-describedby", hintId);
    container.appendChild(renderer.domElement);

    const reducedMotion = prefersReducedMotion();
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = !reducedMotion;
    if (!reducedMotion) {
      controls.dampingFactor = 0.08;
    }
    controls.target.copy(center);
    controls.update();

    const renderFrame = () => {
      controls.update();
      renderer.render(scene, camera);
    };
    const handleControlsChange = () => {
      renderer.render(scene, camera);
    };
    if (reducedMotion) {
      controls.addEventListener("change", handleControlsChange);
    }

    const resize = () => {
      const width = container.clientWidth;
      const height = container.clientHeight;
      if (width === 0 || height === 0) {
        return;
      }
      const previousRatio = renderer.getPixelRatio();
      const nextRatio = rendererPixelRatio();
      if (previousRatio !== nextRatio) {
        renderer.setPixelRatio(nextRatio);
      }
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height, false);
      renderFrame();
    };
    const observer = new ResizeObserver(resize);
    observer.observe(container);

    const rotateCamera = (dTheta: number, dPhi: number) => {
      const offset = camera.position.clone().sub(controls.target);
      const spherical = new THREE.Spherical().setFromVector3(offset);
      spherical.theta += dTheta;
      spherical.phi = THREE.MathUtils.clamp(
        spherical.phi + dPhi,
        0.15,
        Math.PI - 0.15,
      );
      spherical.makeSafe();
      offset.setFromSpherical(spherical);
      camera.position.copy(controls.target).add(offset);
      camera.lookAt(controls.target);
      renderFrame();
    };

    const zoomCamera = (factor: number) => {
      const offset = camera.position.clone().sub(controls.target);
      const clamped = THREE.MathUtils.clamp(
        offset.length() * factor,
        diagonal * 0.25,
        diagonal * 12,
      );
      offset.setLength(clamped);
      camera.position.copy(controls.target).add(offset);
      camera.lookAt(controls.target);
      renderFrame();
    };

    const handleKeydown = (event: KeyboardEvent) => {
      let handled = true;
      switch (event.key) {
        case "ArrowLeft":
          rotateCamera(-Math.PI / 12, 0);
          break;
        case "ArrowRight":
          rotateCamera(Math.PI / 12, 0);
          break;
        case "ArrowUp":
          rotateCamera(0, -Math.PI / 18);
          break;
        case "ArrowDown":
          rotateCamera(0, Math.PI / 18);
          break;
        case "+":
        case "=":
          zoomCamera(0.88);
          break;
        case "-":
        case "_":
          zoomCamera(1.14);
          break;
        default:
          handled = false;
      }
      if (handled) {
        event.preventDefault();
      }
    };
    const focusCanvas = () => {
      renderer.domElement.focus({ preventScroll: true });
    };
    renderer.domElement.addEventListener("keydown", handleKeydown);
    renderer.domElement.addEventListener("pointerdown", focusCanvas);

    let frameId = 0;
    let inView = true;
    const animate = () => {
      frameId = requestAnimationFrame(animate);
      renderFrame();
    };
    const start = () => {
      if (!frameId) {
        frameId = requestAnimationFrame(animate);
      }
    };
    const stop = () => {
      if (frameId) {
        cancelAnimationFrame(frameId);
        frameId = 0;
      }
    };
    const syncPlayback = () => {
      if (reducedMotion) {
        return;
      }
      if (document.hidden || !inView) {
        stop();
      } else {
        start();
      }
    };
    const intersection =
      typeof IntersectionObserver !== "undefined"
        ? new IntersectionObserver(
            (entries) => {
              const entry = entries[0];
              inView = entry ? entry.isIntersecting : true;
              syncPlayback();
            },
            { threshold: 0.05 },
          )
        : null;
    intersection?.observe(container);
    document.addEventListener("visibilitychange", syncPlayback);
    resize();
    renderFrame();
    syncPlayback();

    const world: ViewerWorld = {
      model,
      scene,
      camera,
      renderer,
      controls,
      nodeByTag,
      displacementByTag,
      diagonal,
      baseY,
      topY,
      deformedGroup,
      highlightGroup,
      labelGroup,
      loadGroup,
      reactionGroup,
      render: renderFrame,
    };
    worldRef.current = world;

    return () => {
      stop();
      intersection?.disconnect();
      document.removeEventListener("visibilitychange", syncPlayback);
      renderer.domElement.removeEventListener("keydown", handleKeydown);
      renderer.domElement.removeEventListener("pointerdown", focusCanvas);
      controls.removeEventListener("change", handleControlsChange);
      observer.disconnect();
      controls.dispose();
      if (worldRef.current === world) {
        worldRef.current = null;
      }
      scene.traverse(disposeObject);
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [model, manual2d, hintId]);

  // Perbarui objek dinamis tanpa membangun ulang renderer/kamera.
  useEffect(() => {
    const world = worldRef.current;
    if (!world) {
      return;
    }
    world.displacementByTag = new Map(
      displacements.map((item) => [item.tag, item]),
    );
    clearGroup(world.deformedGroup);
    if (showDeformed) {
      buildDeformedObjects(world, effectiveScale);
    }
    buildHighlightMarker(world, highlightNode, showDeformed, effectiveScale);
    clearGroup(world.labelGroup);
    if (showLabels) {
      buildLabelObjects(world);
    }
    buildLoadObjects(world, loads, displayMode);
    buildReactionObjects(world, reactions, displayMode, showDeformed, effectiveScale);
    world.render();
  }, [
    model,
    displacements,
    reactions,
    loads,
    showDeformed,
    effectiveScale,
    highlightNode,
    manual2d,
    displayMode,
    showLabels,
  ]);

  // Pemutaran deformasi: naik dari 0 ke 1 lalu berhenti; menghormati preferensi gerak.
  useEffect(() => {
    if (!playing) {
      return;
    }
    if (prefersReducedMotion()) {
      setPlaying(false);
      setPlayT(1);
      return;
    }
    const id = window.setInterval(() => {
      setPlayT((current) => {
        if (current >= 0.999) {
          return 0;
        }
        return Math.min(1, current + 0.025);
      });
    }, 40);
    return () => window.clearInterval(id);
  }, [playing]);

  if (!model || model.nodes.length === 0) {
    return (
      <div className="viewer-empty">
        <p>Belum ada model untuk ditampilkan.</p>
      </div>
    );
  }

  const showFallback = webglError || manual2d;

  const unduhPng = async () => {
    setExportMessage(null);
    try {
      if (!showFallback) {
        const world = worldRef.current;
        if (!world) {
          setExportMessage("Kanvas 3D belum siap untuk diekspor.");
          return;
        }
        world.render();
        const dataUrl = world.renderer.domElement.toDataURL("image/png");
        const response = await fetch(dataUrl);
        downloadBlob(await response.blob(), "rangka-3d.png");
        setExportMessage("PNG 3D diunduh.");
        return;
      }
      const svg = svgRef.current;
      if (!svg) {
        setExportMessage("Tampilan 2D belum siap untuk diekspor.");
        return;
      }
      const xml = new XMLSerializer().serializeToString(svg);
      const svgBlob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
      const url = URL.createObjectURL(svgBlob);
      const image = new Image();
      await new Promise<void>((resolve, reject) => {
        image.onload = () => resolve();
        image.onerror = () => reject(new Error("Gagal menggambar SVG ke PNG."));
        image.src = url;
      }).finally(() => URL.revokeObjectURL(url));
      const canvas = document.createElement("canvas");
      canvas.width = 1200;
      canvas.height = 720;
      const context = canvas.getContext("2d");
      if (!context) {
        setExportMessage("Peramban tidak menyediakan kanvas 2D.");
        return;
      }
      context.fillStyle = "#f7f8f6";
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.drawImage(image, 0, 0, canvas.width, canvas.height);
      const blob = await new Promise<Blob | null>((resolve) =>
        canvas.toBlob(resolve, "image/png"),
      );
      if (!blob) {
        setExportMessage("Gagal membuat berkas PNG.");
        return;
      }
      downloadBlob(blob, "rangka-2d.png");
      setExportMessage("PNG 2D diunduh.");
    } catch (caught) {
      setExportMessage(caught instanceof Error ? caught.message : "Ekspor PNG gagal.");
    }
  };

  const unduhSvg = () => {
    setExportMessage(null);
    const svg = svgRef.current;
    if (!svg) {
      setExportMessage("SVG hanya tersedia pada tampilan 2D. Aktifkan Tampilan 2D lalu coba lagi.");
      return;
    }
    const xml = new XMLSerializer().serializeToString(svg);
    downloadBlob(
      new Blob([xml], { type: "image/svg+xml;charset=utf-8" }),
      "rangka-2d.svg",
    );
    setExportMessage("SVG 2D diunduh.");
  };

  return (
    <div className="viewer-shell">
      {showFallback ? (
        <FrameFallback2D
          model={model}
          displacements={displacements}
          reactions={reactions}
          loads={loads}
          showDeformed={showDeformed}
          scaleFactor={scaleFactor}
          playT={playT}
          highlightNode={highlightNode}
          webglTidakTersedia={webglError}
          displayMode={displayMode}
          showLabels={showLabels}
          svgRef={svgRef}
        />
      ) : (
        <div ref={containerRef} className="viewer-canvas-host" />
      )}

      <div className="viewer-toolbar" role="toolbar" aria-label="Kontrol tampilan rangka">
        {!webglError && (
          <button
            type="button"
            className="dexter-button-tertiary viewer-mode-toggle"
            aria-pressed={manual2d}
            onClick={() => setManual2d((current) => !current)}
          >
            Tampilan 2D
          </button>
        )}
        <button
          type="button"
          className="dexter-button-tertiary"
          aria-pressed={showLabels}
          onClick={() => setShowLabels((current) => !current)}
        >
          Label node
        </button>
        <button
          type="button"
          className="dexter-button-tertiary"
          aria-pressed={displayMode === "model"}
          onClick={() => setDisplayMode("model")}
        >
          Model
        </button>
        <button
          type="button"
          className="dexter-button-tertiary"
          aria-pressed={displayMode === "beban"}
          title="Panah beban gravitasi per node dan beban lateral di puncak"
          onClick={() => setDisplayMode("beban")}
        >
          Beban
        </button>
        <button
          type="button"
          className="dexter-button-tertiary"
          aria-pressed={displayMode === "reaksi"}
          title="Panah reaksi translasi di tumpuan; momen ada di tabel hasil"
          onClick={() => setDisplayMode("reaksi")}
        >
          Reaksi
        </button>
        <button
          type="button"
          className="dexter-button-tertiary"
          onClick={() => void unduhPng()}
        >
          Unduh PNG
        </button>
        <button
          type="button"
          className="dexter-button-tertiary"
          disabled={!showFallback}
          title={
            showFallback
              ? "Unduh tampilan SVG saat ini"
              : "SVG tersedia pada Tampilan 2D"
          }
          onClick={unduhSvg}
        >
          Unduh SVG (2D)
        </button>
        <button
          type="button"
          className="dexter-button-tertiary"
          disabled
          title="Gaya dalam elemen belum dihitung oleh Dexter; tidak ditampilkan agar tidak mengarang angka."
        >
          Gaya dalam (belum tersedia)
        </button>
      </div>

      {exportMessage && (
        <p className="viewer-fallback-note" role="status">
          {exportMessage}
        </p>
      )}

      {showDeformed && (
        <div className="viewer-playback">
          <button
            type="button"
            className="dexter-button-tertiary"
            aria-pressed={playing}
            onClick={() => {
              if (!playing && playT >= 0.999) {
                setPlayT(0);
              }
              setPlaying((current) => !current);
            }}
          >
            {playing ? "Jeda deformasi" : "Putar deformasi"}
          </button>
          <label>
            <span>Posisi deformasi {Math.round(playT * 100)}%</span>
            <input
              type="range"
              min={0}
              max={100}
              step={1}
              value={Math.round(playT * 100)}
              onChange={(event) => {
                setPlaying(false);
                setPlayT(Number(event.target.value) / 100);
              }}
            />
          </label>
          <button
            type="button"
            className="dexter-button-tertiary"
            onClick={() => {
              setPlaying(false);
              setPlayT(1);
            }}
          >
            Skala penuh
          </button>
        </div>
      )}

      <p id={hintId} className="viewer-hint">
        {showFallback
          ? "Proyeksi 2D bidang X–Y. Seret untuk menggeser, scroll atau tombol untuk zoom. Tekan Tampilan 2D untuk kembali ke 3D."
          : "Seret untuk memutar · scroll zoom · fokus kanvas: panah putar, +/- zoom"}
      </p>
      {showDeformed && (
        <div className="viewer-legend">
          <span className="legend-swatch legend-deformed" />
          Bentuk terdeformasi ×
          {effectiveScale.toLocaleString("id-ID", { maximumFractionDigits: 1 })}
        </div>
      )}
      {displayMode === "beban" && (
        <p className="viewer-fallback-note">
          Panah oranye menunjukkan beban yang diisi pengguna: gravitasi ke bawah
          di node lantai dan beban lateral di puncak. Ini bukan kombinasi beban
          desain resmi.
        </p>
      )}
      {displayMode === "reaksi" && (
        <p className="viewer-fallback-note">
          Panah hijau menunjukkan reaksi translasi tumpuan (FX, FY, FZ) dari
          hasil solver; momen tumpuan ada di tabel hasil. Reaksi dasar adalah
          jumlah seluruh tumpuan.
        </p>
      )}
      {highlightNode !== null && (
        <div className="viewer-legend viewer-legend-highlight">
          <span className="legend-swatch legend-highlight" />
          Node disorot: {highlightNode}
        </div>
      )}
    </div>
  );
}
