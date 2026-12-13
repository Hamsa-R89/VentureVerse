import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { Layers } from 'lucide-react';
import { useAccessibility } from '../../../context/AccessibilityContext';
import {
  applyArchitecturalLighting,
  configureRenderer,
  createMonitorTexture,
  disposeThreeResources,
  isWebGLAvailable,
} from '../core/sceneUtils';
import {
  createArticulatedMiniatureFigure,
  type CharacterRole,
  type MiniatureCharacterHandle,
} from '../characters/CharacterSystem';

export type DepartmentKind =
  | 'finance'
  | 'marketing'
  | 'operations'
  | 'hr'
  | 'technology'
  | 'strategy'
  | 'analytics'
  | 'studio';

interface MiniatureDepartmentSceneProps {
  department: DepartmentKind;
  industryCode?: string;
  title: string;
  metrics: string[];
  accentColor?: string;
  height?: number;
}

const DEPT_LEAD_ROLE: Record<DepartmentKind, CharacterRole> = {
  finance: 'cfo',
  marketing: 'cmo',
  operations: 'coo',
  hr: 'hr',
  technology: 'cto',
  strategy: 'ceo',
  analytics: 'cfo',
  studio: 'founder',
};

export function MiniatureDepartmentScene({
  department,
  industryCode = 'foodtech',
  title,
  metrics,
  accentColor = '#37d6c0',
  height = 240,
}: MiniatureDepartmentSceneProps) {
  const { reducedMotion, disable3D } = useAccessibility();
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [webglOk, setWebglOk] = useState<boolean>(() => isWebGLAvailable());

  const useFallback = disable3D || !webglOk;

  useEffect(() => {
    if (useFallback) return;
    const container = mountRef.current;
    if (!container) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = configureRenderer(container, 1.5);
    } catch {
      setWebglOk(false);
      return;
    }

    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#0a1124');
    applyArchitecturalLighting(scene, 'interior');

    const width = container.clientWidth || 720;
    const h = container.clientHeight || height;
    const camera = new THREE.PerspectiveCamera(35, width / h, 0.1, 70);
    camera.position.set(5.2, 4.1, 5.4);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.enablePan = false;
    controls.minDistance = 4.2;
    controls.maxDistance = 10;
    controls.maxPolarAngle = Math.PI / 2.2;
    controls.target.set(0, 0.8, 0);

    // Cutaway Office Floor & Walls
    const floor = new THREE.Mesh(
      new THREE.BoxGeometry(7.2, 0.18, 5.4),
      new THREE.MeshStandardMaterial({ color: '#162138', roughness: 0.72 }),
    );
    floor.position.y = -0.09;
    floor.receiveShadow = true;
    scene.add(floor);

    const backWall = new THREE.Mesh(
      new THREE.BoxGeometry(7.2, 2.6, 0.14),
      new THREE.MeshStandardMaterial({ color: '#111a2e', roughness: 0.65 }),
    );
    backWall.position.set(0, 1.3, -2.63);
    scene.add(backWall);

    const leftWall = new THREE.Mesh(
      new THREE.BoxGeometry(0.14, 2.6, 5.4),
      new THREE.MeshStandardMaterial({ color: '#0f172a', roughness: 0.65 }),
    );
    leftWall.position.set(-3.53, 1.3, 0);
    scene.add(leftWall);

    // Live Wall Dashboard Screen
    const monitorTex = createMonitorTexture(title, metrics, accentColor);
    const frameMat = new THREE.MeshStandardMaterial({ color: '#334155', metalness: 0.65, roughness: 0.35 });
    const wallScreenBezel = new THREE.Mesh(new THREE.BoxGeometry(3.4, 1.45, 0.1), frameMat);
    wallScreenBezel.position.set(0.3, 1.55, -2.52);
    scene.add(wallScreenBezel);

    const wallScreen = new THREE.Mesh(
      new THREE.PlaneGeometry(3.2, 1.28),
      new THREE.MeshBasicMaterial({ map: monitorTex ?? undefined, color: '#ffffff' }),
    );
    wallScreen.position.set(0.3, 1.55, -2.46);
    scene.add(wallScreen);

    // Two Workstations with Desks, Dual Monitors & Typing Employees
    const deskMat = new THREE.MeshStandardMaterial({ color: '#3b281c', roughness: 0.45 });
    const figures: MiniatureCharacterHandle[] = [];

    const deskPositions: [number, number, CharacterRole][] = [
      [-1.3, 0.3, DEPT_LEAD_ROLE[department]],
      [1.3, 0.3, 'employee'],
    ];

    deskPositions.forEach(([dx, dz, role], idx) => {
      const desk = new THREE.Mesh(new THREE.BoxGeometry(1.65, 0.08, 0.85), deskMat);
      desk.position.set(dx, 0.72, dz);
      desk.castShadow = true;
      desk.receiveShadow = true;
      scene.add(desk);

      // Desk legs
      const legL = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.72, 0.72), frameMat);
      legL.position.set(dx - 0.72, 0.36, dz);
      const legR = legL.clone();
      legR.position.x = dx + 0.72;
      scene.add(legL, legR);

      // Glowing monitor
      const mon = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.38, 0.05), frameMat);
      mon.position.set(dx, 1.02, dz - 0.22);
      const monFace = new THREE.Mesh(
        new THREE.PlaneGeometry(0.56, 0.32),
        new THREE.MeshBasicMaterial({ color: idx === 0 ? accentColor : '#38bdf8' }),
      );
      monFace.position.set(dx, 1.02, dz - 0.19);
      scene.add(mon, monFace);

      // Articulated miniature worker typing at desk
      const fig = createArticulatedMiniatureFigure(role, { seated: true, scale: 0.85 });
      fig.group.position.set(dx, 0.08, dz + 0.48);
      fig.group.rotation.y = Math.PI;
      fig.setAction(idx === 0 ? 'Type' : 'Listen');
      scene.add(fig.group);
      figures.push(fig);
    });

    // Industry-Specific Miniature Props on the Left Side of the Room
    if (department === 'technology' || industryCode === 'saas' || industryCode === 'fintech') {
      // Miniature Server Racks with blinking LED strips
      for (let i = 0; i < 2; i += 1) {
        const rack = new THREE.Mesh(new THREE.BoxGeometry(0.65, 1.75, 0.65), frameMat);
        rack.position.set(-2.95, 0.88, -1.5 + i * 1.1);
        rack.castShadow = true;
        const led = new THREE.Mesh(
          new THREE.BoxGeometry(0.06, 1.3, 0.06),
          new THREE.MeshBasicMaterial({ color: accentColor }),
        );
        led.position.set(-2.61, 0.95, -1.5 + i * 1.1);
        scene.add(rack, led);
      }
    } else if (industryCode === 'ecommerce' && department === 'operations') {
      // Miniature Fulfillment Shelving
      const shelf = new THREE.Mesh(new THREE.BoxGeometry(0.6, 1.6, 2.0), frameMat);
      shelf.position.set(-2.95, 0.8, -0.8);
      const boxMat = new THREE.MeshStandardMaterial({ color: '#d97706', roughness: 0.8 });
      for (let y = 0.4; y <= 1.2; y += 0.4) {
        const parcel = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.26, 0.4), boxMat);
        parcel.position.set(-2.85, y, -1.2 + y * 0.5);
        scene.add(parcel);
      }
      scene.add(shelf);
    } else if (industryCode === 'agritech' && department === 'operations') {
      // Smart Hydroponic Planter Rack
      const planter = new THREE.Mesh(
        new THREE.BoxGeometry(0.7, 0.6, 1.8),
        new THREE.MeshStandardMaterial({ color: '#14532d', roughness: 0.7 }),
      );
      planter.position.set(-2.9, 0.3, -0.8);
      const leaves = new THREE.Mesh(
        new THREE.BoxGeometry(0.55, 0.35, 1.65),
        new THREE.MeshStandardMaterial({ color: '#22c55e', emissive: '#15803d', emissiveIntensity: 0.3 }),
      );
      leaves.position.set(-2.9, 0.72, -0.8);
      scene.add(planter, leaves);
    } else {
      // Architectural potted plant & planning whiteboard
      const pot = new THREE.Mesh(
        new THREE.CylinderGeometry(0.22, 0.16, 0.36, 10),
        new THREE.MeshStandardMaterial({ color: '#475569' }),
      );
      pot.position.set(-2.9, 0.18, -1.8);
      const plant = new THREE.Mesh(
        new THREE.SphereGeometry(0.32, 10, 10),
        new THREE.MeshStandardMaterial({ color: '#15803d', roughness: 0.85 }),
      );
      plant.position.set(-2.9, 0.58, -1.8);
      scene.add(pot, plant);
    }

    const clock = new THREE.Clock();
    let rafId = 0;
    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const delta = clock.getDelta();
      const elapsed = clock.getElapsedTime();
      if (!reducedMotion) {
        for (const f of figures) f.update(elapsed, delta);
      }
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    const handleResize = () => {
      if (!container) return;
      const nw = container.clientWidth || 720;
      const nh = container.clientHeight || height;
      camera.aspect = nw / nh;
      camera.updateProjectionMatrix();
      renderer.setSize(nw, nh);
    };
    window.addEventListener('resize', handleResize);

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener('resize', handleResize);
      controls.dispose();
      disposeThreeResources(scene, renderer);
    };
  }, [useFallback, reducedMotion, department, industryCode, title, metrics, accentColor, height]);

  return (
    <div className="overflow-hidden rounded-3xl border border-white/10 bg-[#0A1124]">
      <div className="flex items-center justify-between gap-2 border-b border-white/10 bg-[#111A2E]/90 px-4 py-2">
        <div className="flex items-center gap-2">
          <Layers className="h-3.5 w-3.5 text-[#37D6C0]" />
          <span className="text-xs font-bold text-[#F5F7FF]">{title}</span>
        </div>
        <span className="text-[10px] uppercase tracking-wider text-[#9BA9C2]">
          {industryCode} · Miniature Office
        </span>
      </div>
      {useFallback ? (
        <div className="flex flex-wrap items-center justify-between gap-3 p-4 text-xs text-[#9BA9C2]">
          <span>2D Mode Active · {title}</span>
          <div className="flex flex-wrap gap-2">
            {metrics.slice(0, 3).map((m) => (
              <span key={m} className="rounded-lg border border-white/10 bg-white/5 px-2.5 py-1 text-[#F5F7FF]">
                {m}
              </span>
            ))}
          </div>
        </div>
      ) : (
        <div ref={mountRef} style={{ height }} className="w-full" aria-label={title} />
      )}
    </div>
  );
}
