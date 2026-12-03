import { useEffect, useRef } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

import type { DisplacementOut, ModelOut } from "../types";

interface FrameViewerProps {
  model: ModelOut | null;
  displacements: DisplacementOut[];
  showDeformed: boolean;
  scaleFactor: number;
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
  if (object instanceof THREE.Line || object instanceof THREE.Points) {
    object.geometry.dispose();
    const material = object.material;
    if (Array.isArray(material)) {
      material.forEach((item) => item.dispose());
    } else {
      material.dispose();
    }
  }
}

export default function FrameViewer({
  model,
  displacements,
  showDeformed,
  scaleFactor,
}: FrameViewerProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || !model || model.nodes.length === 0) {
      return;
    }

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0b1120);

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

      const target =
        element.element_type === "column" ? columns : beams;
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
      scene.add(createLines(columns, 0x38bdf8, 0.38));
    }
    if (beams.length > 0) {
      scene.add(createLines(beams, 0x2dd4bf, 0.38));
    }
    if (showDeformed && deformedColumns.length > 0) {
      scene.add(createLines(deformedColumns, 0xf59e0b, 0.95));
    }
    if (showDeformed && deformedBeams.length > 0) {
      scene.add(createLines(deformedBeams, 0xfbbf24, 0.95));
    }

    const pointGeometry = new THREE.BufferGeometry().setFromPoints(nodePositions);
    const pointMaterial = new THREE.PointsMaterial({
      color: 0xcbd5e1,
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
        color: 0xfbbf24,
        size: Math.max(diagonal * 0.011, 0.07),
        sizeAttenuation: true,
      });
      scene.add(new THREE.Points(deformedGeometry, deformedMaterial));
    }

    const gridSize = Math.max(size.x, size.z, 5.0) * 1.7;
    const grid = new THREE.GridHelper(gridSize, 10, 0x1e293b, 0x172033);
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

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(container.clientWidth || 1, container.clientHeight || 1, false);
    renderer.domElement.className = "viewer-canvas";
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.target.copy(center);
    controls.update();

    const resize = () => {
      const width = container.clientWidth;
      const height = container.clientHeight;
      if (width === 0 || height === 0) {
        return;
      }
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height, false);
    };
    const observer = new ResizeObserver(resize);
    observer.observe(container);
    resize();

    let animationFrame = 0;
    const animate = () => {
      animationFrame = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(animationFrame);
      observer.disconnect();
      controls.dispose();
      scene.traverse(disposeObject);
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [model, displacements, showDeformed, scaleFactor]);

  if (!model || model.nodes.length === 0) {
    return (
      <div className="viewer-empty">
        <p>Belum ada model untuk ditampilkan.</p>
      </div>
    );
  }

  return (
    <div className="viewer-shell">
      <div ref={containerRef} className="viewer-canvas-host" />
      <div className="viewer-hint">Klik-drag untuk memutar · scroll untuk zoom</div>
      {showDeformed && (
        <div className="viewer-legend">
          <span className="legend-swatch legend-deformed" />
          Bentuk terdeformasi ×
          {scaleFactor.toLocaleString("id-ID", { maximumFractionDigits: 1 })}
        </div>
      )}
    </div>
  );
}
