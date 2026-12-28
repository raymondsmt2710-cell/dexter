import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

import type { DisplacementOut, ModelOut } from "../types";

interface FrameViewerProps {
  model: ModelOut | null;
  displacements: DisplacementOut[];
  showDeformed: boolean;
  scaleFactor: number;
  highlightNode?: number | null;
}

const COLOR_PAPER = 0xf7f8f6;
const COLOR_COLUMN = 0x1f5aa6;
const COLOR_BEAM = 0x46535f;
const COLOR_DEFORMED = 0xb07a00;
const COLOR_POINT = 0x17212b;
const COLOR_HIGHLIGHT = 0xc23b32;

const KEYBOARD_HELP =
  "Viewer rangka 3D. Gunakan tombol panah untuk memutar, tombol plus dan minus untuk zoom.";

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
    object instanceof THREE.Mesh
  ) {
    object.geometry.dispose();
    const material = object.material;
    if (Array.isArray(material)) {
      material.forEach((item) => item.dispose());
    } else {
      material.dispose();
    }
  }
}

interface FallbackProps {
  model: ModelOut;
  displacements: DisplacementOut[];
  showDeformed: boolean;
  scaleFactor: number;
  highlightNode: number | null;
}

/** Proyeksi 2D sederhana (bidang X-Y) bila WebGL tidak tersedia. */
function FrameFallback2D({
  model,
  displacements,
  showDeformed,
  scaleFactor,
  highlightNode,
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
  const displacementByTag = new Map(
    displacements.map((item) => [item.tag, item]),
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
      node.x + (displacement?.ux ?? 0) * scaleFactor,
      node.y + (displacement?.uy ?? 0) * scaleFactor,
    );
  })();

  return (
    <div
      className="viewer-fallback"
      role="img"
      aria-label={`Tampilan 2D rangka dengan ${nodes.length} node. WebGL tidak tersedia.`}
    >
      <svg
        className="viewer-fallback-svg"
        viewBox={`0 0 ${width} ${height}`}
        aria-hidden="true"
      >
        <rect x="0" y="0" width={width} height={height} fill="#f7f8f6" />
        {model.elements.map((element) => {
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
              a.x + (da?.ux ?? 0) * scaleFactor,
              a.y + (da?.uy ?? 0) * scaleFactor,
            );
            const p2 = project(
              b.x + (db?.ux ?? 0) * scaleFactor,
              b.y + (db?.uy ?? 0) * scaleFactor,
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
      </svg>
      <p className="viewer-fallback-note">
        WebGL tidak tersedia di perangkat ini. Menampilkan proyeksi 2D rangka
        (bidang X–Y).
      </p>
    </div>
  );
}

export default function FrameViewer({
  model,
  displacements,
  showDeformed,
  scaleFactor,
  highlightNode = null,
}: FrameViewerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [webglError, setWebglError] = useState(false);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || !model || model.nodes.length === 0) {
      return;
    }

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true });
    } catch {
      setWebglError(true);
      return;
    }
    setWebglError(false);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(COLOR_PAPER);

    const nodeByTag = new Map(model.nodes.map((node) => [node.tag, node]));
    const displacementByTag = new Map(
      displacements.map((item) => [item.tag, item]),
    );
    const nodePositions = model.nodes.map(
      (node) => new THREE.Vector3(node.x, node.y, node.z),
    );
    const bounds = new THREE.Box3().setFromPoints(nodePositions);
    const size = bounds.getSize(new THREE.Vector3());
    const center = bounds.getCenter(new THREE.Vector3());
    const diagonal = Math.max(size.length(), 1.0);
    const baseY = Math.min(...model.nodes.map((node) => node.y));

    const columns: number[] = [];
    const beams: number[] = [];
    const deformedColumns: number[] = [];
    const deformedBeams: number[] = [];

    for (const element of model.elements) {
      const nodeI = nodeByTag.get(element.node_i);
      const nodeJ = nodeByTag.get(element.node_j);
      if (!nodeI || !nodeJ) {
        continue;
      }

      const target = element.element_type === "column" ? columns : beams;
      target.push(nodeI.x, nodeI.y, nodeI.z, nodeJ.x, nodeJ.y, nodeJ.z);

      if (showDeformed) {
        const displacementI = displacementByTag.get(nodeI.tag);
        const displacementJ = displacementByTag.get(nodeJ.tag);
        const deformedTarget =
          element.element_type === "column" ? deformedColumns : deformedBeams;
        deformedTarget.push(
          nodeI.x + (displacementI?.ux ?? 0) * scaleFactor,
          nodeI.y + (displacementI?.uy ?? 0) * scaleFactor,
          nodeI.z + (displacementI?.uz ?? 0) * scaleFactor,
          nodeJ.x + (displacementJ?.ux ?? 0) * scaleFactor,
          nodeJ.y + (displacementJ?.uy ?? 0) * scaleFactor,
          nodeJ.z + (displacementJ?.uz ?? 0) * scaleFactor,
        );
      }
    }

    if (columns.length > 0) {
      scene.add(createLines(columns, COLOR_COLUMN, 0.9));
    }
    if (beams.length > 0) {
      scene.add(createLines(beams, COLOR_BEAM, 0.85));
    }
    if (showDeformed && deformedColumns.length > 0) {
      scene.add(createLines(deformedColumns, COLOR_DEFORMED, 0.95));
    }
    if (showDeformed && deformedBeams.length > 0) {
      scene.add(createLines(deformedBeams, COLOR_DEFORMED, 0.95));
    }

    const pointGeometry = new THREE.BufferGeometry().setFromPoints(nodePositions);
    const pointMaterial = new THREE.PointsMaterial({
      color: COLOR_POINT,
      size: Math.max(diagonal * 0.009, 0.06),
      sizeAttenuation: true,
    });
    scene.add(new THREE.Points(pointGeometry, pointMaterial));

    if (showDeformed) {
      const deformedPoints = model.nodes.map((node) => {
        const displacement = displacementByTag.get(node.tag);
        return new THREE.Vector3(
          node.x + (displacement?.ux ?? 0) * scaleFactor,
          node.y + (displacement?.uy ?? 0) * scaleFactor,
          node.z + (displacement?.uz ?? 0) * scaleFactor,
        );
      });
      const deformedGeometry = new THREE.BufferGeometry().setFromPoints(
        deformedPoints,
      );
      const deformedMaterial = new THREE.PointsMaterial({
        color: COLOR_DEFORMED,
        size: Math.max(diagonal * 0.011, 0.07),
        sizeAttenuation: true,
      });
      scene.add(new THREE.Points(deformedGeometry, deformedMaterial));
    }

    if (highlightNode !== null) {
      const node = nodeByTag.get(highlightNode);
      if (node) {
        const displacement = showDeformed
          ? displacementByTag.get(highlightNode)
          : undefined;
        const marker = new THREE.Mesh(
          new THREE.SphereGeometry(Math.max(diagonal * 0.032, 0.12), 20, 16),
          new THREE.MeshBasicMaterial({ color: COLOR_HIGHLIGHT }),
        );
        marker.position.set(
          node.x + (displacement?.ux ?? 0) * scaleFactor,
          node.y + (displacement?.uy ?? 0) * scaleFactor,
          node.z + (displacement?.uz ?? 0) * scaleFactor,
        );
        marker.name = `highlight-node-${highlightNode}`;
        scene.add(marker);
      }
    }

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
    renderer.domElement.setAttribute("aria-label", KEYBOARD_HELP);
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.target.copy(center);
    controls.update();

    const renderFrame = () => {
      controls.update();
      renderer.render(scene, camera);
    };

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
    resize();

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
    renderFrame();
    syncPlayback();

    return () => {
      stop();
      intersection?.disconnect();
      document.removeEventListener("visibilitychange", syncPlayback);
      renderer.domElement.removeEventListener("keydown", handleKeydown);
      renderer.domElement.removeEventListener("pointerdown", focusCanvas);
      observer.disconnect();
      controls.dispose();
      scene.traverse(disposeObject);
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [model, displacements, showDeformed, scaleFactor, highlightNode]);

  if (!model || model.nodes.length === 0) {
    return (
      <div className="viewer-empty">
        <p>Belum ada model untuk ditampilkan.</p>
      </div>
    );
  }

  return (
    <div className="viewer-shell">
      {webglError ? (
        <FrameFallback2D
          model={model}
          displacements={displacements}
          showDeformed={showDeformed}
          scaleFactor={scaleFactor}
          highlightNode={highlightNode}
        />
      ) : (
        <div ref={containerRef} className="viewer-canvas-host" />
      )}
      <div className="viewer-hint">
        Seret untuk memutar · scroll zoom · fokus kanvas: panah putar, +/− zoom
      </div>
      {showDeformed && (
        <div className="viewer-legend">
          <span className="legend-swatch legend-deformed" />
          Bentuk terdeformasi ×
          {scaleFactor.toLocaleString("id-ID", { maximumFractionDigits: 1 })}
        </div>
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
