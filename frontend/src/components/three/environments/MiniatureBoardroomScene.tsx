import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { Users } from 'lucide-react';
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

export interface BoardroomExecutive {
  role: CharacterRole;
  label: string;
  name: string;
  sentiment?: string;
}

interface MiniatureBoardroomSceneProps {
  headline: string;
  metrics: string[];
  severity?: string;
  activeSpeakerRole?: CharacterRole | null;
  executives?: BoardroomExecutive[];
  onSelectExecutive?: (role: CharacterRole) => void;
  height?: number;
}

const DEFAULT_EXECUTIVES: BoardroomExecutive[] = [
  { role: 'founder', label: 'CEO / Founder', name: 'You (Founder)' },
  { role: 'cfo', label: 'CFO', name: 'Finance Lead' },
  { role: 'coo', label: 'COO', name: 'Operations Lead' },
  { role: 'cmo', label: 'CMO', name: 'Marketing Lead' },
  { role: 'hr', label: 'HR', name: 'People Lead' },
  { role: 'cto', label: 'CTO', name: 'Technology Lead' },
];

export function MiniatureBoardroomScene({
  headline,
  metrics,
  severity = 'medium',
  activeSpeakerRole = 'cfo',
  executives = DEFAULT_EXECUTIVES,
  onSelectExecutive,
  height = 340,
}: MiniatureBoardroomSceneProps) {
  const { reducedMotion, disable3D } = useAccessibility();
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [webglOk, setWebglOk] = useState<boolean>(() => isWebGLAvailable());
  const figuresRef = useRef<Map<CharacterRole, MiniatureCharacterHandle>>(new Map());
  const activeSpeakerRef = useRef<CharacterRole | null>(activeSpeakerRole);

  useEffect(() => {
    activeSpeakerRef.current = activeSpeakerRole;
    figuresRef.current.forEach((fig, role) => {
      const speaking = role === activeSpeakerRole;
      fig.setAction(speaking ? 'Present' : 'Listen');
      fig.setHighlighted(speaking);
    });
  }, [activeSpeakerRole]);

  const useFallback = disable3D || !webglOk;

  useEffect(() => {
    if (useFallback) return;
    const container = mountRef.current;
    if (!container) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = configureRenderer(container, 1.75);
    } catch {
      setWebglOk(false);
      return;
    }

    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#091022');
    applyArchitecturalLighting(scene, 'boardroom');

    const width = container.clientWidth || 720;
    const h = container.clientHeight || height;
    const camera = new THREE.PerspectiveCamera(36, width / h, 0.1, 80);
    camera.position.set(5.4, 4.3, 6.2);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.enablePan = false;
    controls.minDistance = 4.5;
    controls.maxDistance = 12;
    controls.maxPolarAngle = Math.PI / 2.2;
    controls.target.set(0, 0.85, -0.2);

    // Architectural Cutaway Floor & Carpet
    const floor = new THREE.Mesh(
      new THREE.BoxGeometry(8.2, 0.2, 6.6),
      new THREE.MeshStandardMaterial({ color: '#141e33', roughness: 0.78 }),
    );
    floor.position.y = -0.1;
    floor.receiveShadow = true;
    scene.add(floor);

    const rug = new THREE.Mesh(
      new THREE.BoxGeometry(5.6, 0.03, 3.8),
      new THREE.MeshStandardMaterial({ color: '#1b2845', roughness: 0.9 }),
    );
    rug.position.y = 0.015;
    rug.receiveShadow = true;
    scene.add(rug);

    // Back Presentation Wall + Glass Curtain Side Wall
    const backWall = new THREE.Mesh(
      new THREE.BoxGeometry(8.2, 3.1, 0.18),
      new THREE.MeshStandardMaterial({ color: '#111a2e', roughness: 0.65 }),
    );
    backWall.position.set(0, 1.55, -3.2);
    backWall.receiveShadow = true;
    scene.add(backWall);

    const glassWall = new THREE.Mesh(
      new THREE.BoxGeometry(0.1, 3.0, 6.4),
      new THREE.MeshStandardMaterial({
        color: '#93c5fd',
        transparent: true,
        opacity: 0.16,
        roughness: 0.1,
        metalness: 0.6,
      }),
    );
    glassWall.position.set(-4.05, 1.5, 0);
    scene.add(glassWall);

    // Mullion frames for glass wall
    const frameMat = new THREE.MeshStandardMaterial({ color: '#334155', metalness: 0.7, roughness: 0.35 });
    for (let z = -3.0; z <= 3.0; z += 1.5) {
      const mullion = new THREE.Mesh(new THREE.BoxGeometry(0.14, 3.05, 0.08), frameMat);
      mullion.position.set(-4.05, 1.52, z);
      scene.add(mullion);
    }

    // Large Live Presentation Screen on Back Wall
    const accentHex =
      severity === 'critical' || severity === 'high' ? '#ff647c' : '#37d6c0';
    const screenTex = createMonitorTexture(headline, metrics, accentHex);
    const screenBezel = new THREE.Mesh(new THREE.BoxGeometry(4.2, 1.85, 0.12), frameMat);
    screenBezel.position.set(0, 1.85, -3.06);
    scene.add(screenBezel);

    const screenFace = new THREE.Mesh(
      new THREE.PlaneGeometry(3.96, 1.64),
      new THREE.MeshBasicMaterial({ map: screenTex ?? undefined, color: screenTex ? '#ffffff' : '#0f172a' }),
    );
    screenFace.position.set(0, 1.85, -2.99);
    scene.add(screenFace);

    // Executive Wood & Glass Conference Table
    const woodMat = new THREE.MeshStandardMaterial({ color: '#452c1e', roughness: 0.38, metalness: 0.15 });
    const tableTop = new THREE.Mesh(new THREE.BoxGeometry(4.0, 0.1, 1.9), woodMat);
    tableTop.position.set(0, 0.76, 0.1);
    tableTop.castShadow = true;
    tableTop.receiveShadow = true;
    scene.add(tableTop);

    const glassInlay = new THREE.Mesh(
      new THREE.BoxGeometry(3.2, 0.02, 1.1),
      new THREE.MeshStandardMaterial({
        color: '#0f172a',
        roughness: 0.12,
        metalness: 0.85,
      }),
    );
    glassInlay.position.set(0, 0.815, 0.1);
    scene.add(glassInlay);

    const tableBaseL = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.74, 1.1), frameMat);
    tableBaseL.position.set(-1.3, 0.37, 0.1);
    const tableBaseR = tableBaseL.clone();
    tableBaseR.position.x = 1.3;
    scene.add(tableBaseL, tableBaseR);

    // 6 Executive Seats + Laptops + Articulated Miniature Figures
    const seatSlots: { role: CharacterRole; pos: [number, number, number]; rotY: number }[] = [
      { role: 'founder', pos: [-2.35, 0, 0.1], rotY: Math.PI / 2 },
      { role: 'cfo', pos: [-1.1, 0, -1.18], rotY: 0 },
      { role: 'coo', pos: [0.0, 0, -1.18], rotY: 0 },
      { role: 'cmo', pos: [1.1, 0, -1.18], rotY: 0 },
      { role: 'hr', pos: [-0.8, 0, 1.38], rotY: Math.PI },
      { role: 'cto', pos: [0.8, 0, 1.38], rotY: Math.PI },
    ];

    const chairLeather = new THREE.MeshStandardMaterial({ color: '#1e293b', roughness: 0.55 });
    const laptopMat = new THREE.MeshStandardMaterial({ color: '#64748b', metalness: 0.75, roughness: 0.25 });
    const laptopScreenMat = new THREE.MeshBasicMaterial({ color: '#38bdf8' });

    const createdFigures = new Map<CharacterRole, MiniatureCharacterHandle>();

    for (const slot of seatSlots) {
      // Executive chair
      const chair = new THREE.Group();
      chair.position.set(slot.pos[0], 0, slot.pos[2]);
      chair.rotation.y = slot.rotY;

      const seat = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.08, 0.44), chairLeather);
      seat.position.y = 0.44;
      const back = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.52, 0.08), chairLeather);
      back.position.set(0, 0.72, -0.2);
      const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.06, 0.42, 8), frameMat);
      stem.position.y = 0.21;
      chair.add(seat, back, stem);
      scene.add(chair);

      // Seated articulated miniature executive
      const fig = createArticulatedMiniatureFigure(slot.role, { seated: true, scale: 0.92 });
      fig.group.position.set(slot.pos[0], 0.12, slot.pos[2]);
      fig.group.rotation.y = slot.rotY;
      const isSpeaker = slot.role === activeSpeakerRef.current;
      fig.setAction(isSpeaker ? 'Present' : 'Listen');
      fig.setHighlighted(isSpeaker);
      scene.add(fig.group);
      createdFigures.set(slot.role, fig);

      // Miniature laptop on table facing executive
      const laptop = new THREE.Group();
      const inwardX = slot.pos[0] * 0.7;
      const inwardZ = slot.pos[2] > 0.5 ? 0.72 : slot.pos[2] < -0.5 ? -0.52 : 0.1;
      laptop.position.set(inwardX, 0.82, inwardZ);
      laptop.rotation.y = slot.rotY;
      const kb = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.02, 0.22), laptopMat);
      const lid = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.2, 0.02), laptopMat);
      lid.position.set(0, 0.1, 0.1);
      lid.rotation.x = -0.25;
      const glow = new THREE.Mesh(new THREE.PlaneGeometry(0.28, 0.16), laptopScreenMat);
      glow.position.set(0, 0.1, 0.088);
      glow.rotation.x = -0.25;
      glow.rotation.y = Math.PI;
      laptop.add(kb, lid, glow);
      scene.add(laptop);
    }

    figuresRef.current = createdFigures;

    const clock = new THREE.Clock();
    let rafId = 0;
    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const delta = clock.getDelta();
      const elapsed = clock.getElapsedTime();
      if (!reducedMotion) {
        createdFigures.forEach((fig) => fig.update(elapsed, delta));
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
      figuresRef.current.clear();
      disposeThreeResources(scene, renderer);
    };
  }, [useFallback, reducedMotion, headline, metrics, severity, height]);

  return (
    <div className="overflow-hidden rounded-3xl border border-white/10 bg-[#091022]">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 bg-[#111A2E]/90 px-4 py-2.5">
        <div className="flex items-center gap-2">
          <Users className="h-4 w-4 text-[#37D6C0]" />
          <span className="text-xs font-bold text-[#F5F7FF]">
            Miniature Executive Boardroom · Live Session State
          </span>
        </div>
        <span className="rounded-full border border-white/10 bg-white/5 px-2.5 py-0.5 text-[10px] text-[#9BA9C2]">
          Architectural Miniature Stand-Ins · GLB Rig Ready
        </span>
      </div>

      {useFallback ? (
        <div className="flex flex-col items-center justify-center p-8 text-center" style={{ minHeight: height }}>
          <p className="text-sm font-semibold text-[#F5F7FF]">{headline}</p>
          <p className="mt-1 text-xs text-[#9BA9C2]">
            2D Accessible Boardroom Mode active. Select any executive below to review their perspective.
          </p>
        </div>
      ) : (
        <div ref={mountRef} style={{ height }} className="w-full" aria-label="Interactive 3D Miniature Boardroom" />
      )}

      {/* Interactive Executive Speaker Bar */}
      <div className="flex flex-wrap items-center gap-2 border-t border-white/10 bg-[#0B132B]/90 px-4 py-2.5">
        <span className="text-[11px] font-semibold text-[#9BA9C2]">Active Speaker:</span>
        {executives.map((ex) => {
          const active = activeSpeakerRole === ex.role;
          return (
            <button
              key={ex.role}
              type="button"
              onClick={() => onSelectExecutive?.(ex.role)}
              className={`rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition ${
                active
                  ? 'border-[#37D6C0] bg-[#37D6C0]/15 text-[#F5F7FF]'
                  : 'border-white/10 bg-white/5 text-[#9BA9C2] hover:border-white/25 hover:text-[#F5F7FF]'
              }`}
            >
              {ex.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
