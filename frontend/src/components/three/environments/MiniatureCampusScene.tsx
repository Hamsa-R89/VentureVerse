import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { Box, Building2, Eye, RotateCw } from 'lucide-react';
import { useAccessibility } from '../../../context/AccessibilityContext';
import { Badge } from '../../ui/Primitives';
import {
  applyArchitecturalLighting,
  configureRenderer,
  createCampusGroundTexture,
  createWindowGridTexture,
  disposeThreeResources,
  isWebGLAvailable,
} from '../core/sceneUtils';

export interface CampusBuilding {
  id: string;
  name: string;
  department: string;
  subtitle: string;
  metricLabel?: string;
  metricValue?: string;
  color: string;
  status?: 'healthy' | 'warning' | 'critical';
  position: [number, number, number];
  size: [number, number, number];
  route?: string;
  unlocked?: boolean;
}

export const TEN_CAMPUS_BUILDINGS: CampusBuilding[] = [
  {
    id: 'hq',
    name: 'Executive HQ Tower',
    department: 'Executive HQ',
    subtitle: 'Central startup command, capital allocation & strategy',
    color: '#10b981',
    position: [0, 0, 0],
    size: [2.2, 3.3, 2.0],
  },
  {
    id: 'finance',
    name: 'Finance Citadel',
    department: 'Finance',
    subtitle: 'Cash runway, Decimal revenue, expenses & break-even',
    color: '#20d6c9',
    position: [3.6, 0, -1.8],
    size: [1.8, 2.5, 1.7],
  },
  {
    id: 'marketing',
    name: 'Marketing Arena',
    department: 'Marketing',
    subtitle: '₹1,00,000 multi-channel campaigns, CAC & ROI',
    color: '#38e8da',
    position: [-3.6, 0, -1.8],
    size: [1.9, 2.2, 1.7],
  },
  {
    id: 'operations',
    name: 'Operations Center',
    department: 'Operations',
    subtitle: 'Fulfillment capacity, service throughput & decisions',
    color: '#20d6c9',
    position: [-3.6, 0, 1.8],
    size: [2.1, 1.8, 1.9],
  },
  {
    id: 'hr',
    name: 'HR & People Center',
    department: 'Human Resources',
    subtitle: 'Hiring, morale, productivity & team resilience',
    color: '#f472b6',
    position: [3.6, 0, 1.8],
    size: [1.7, 2.0, 1.7],
  },
  {
    id: 'technology',
    name: 'Technology & AI Lab',
    department: 'Technology',
    subtitle: 'Platform reliability, Gemini Mentors & Specialist AI',
    color: '#20d6c9',
    position: [0, 0, -3.7],
    size: [2.0, 2.6, 1.7],
  },
  {
    id: 'boardroom',
    name: 'Executive Boardroom',
    department: 'Boardroom Crisis',
    subtitle: 'Glass conference wing for real metric-triggered crises',
    color: '#ff647c',
    position: [2.2, 0, 3.8],
    size: [1.8, 1.6, 1.5],
  },
  {
    id: 'strategy',
    name: 'Strategy Studio',
    department: 'Strategy & Frameworks',
    subtitle: 'SWOT, Business Model Canvas & concept graph',
    color: '#38e8da',
    position: [-2.2, 0, 3.8],
    size: [1.7, 1.7, 1.5],
  },
  {
    id: 'analytics',
    name: 'Analytics Observatory',
    department: 'Business Analytics',
    subtitle: 'Performance telemetry, mastery trends & session replays',
    color: '#60a5fa',
    position: [3.8, 0, -4.1],
    size: [1.5, 2.2, 1.5],
  },
  {
    id: 'workspace',
    name: 'Employee Workspace',
    department: 'Open Studio & Missions',
    subtitle: 'Active missions, team desks & founder reflections',
    color: '#a8e7f5',
    position: [-3.8, 0, -4.1],
    size: [1.6, 1.6, 1.5],
  },
];

interface MiniatureCampusSceneProps {
  buildings?: CampusBuilding[];
  industryCode?: string;
  hqTier?: number;
  dayMode?: boolean;
  height?: number;
  title?: string;
  onSelectBuilding?: (building: CampusBuilding) => void;
  compact?: boolean;
}

export function MiniatureCampusScene({
  buildings = TEN_CAMPUS_BUILDINGS,
  industryCode = 'foodtech',
  hqTier = 1,
  dayMode = false,
  height = 400,
  title = 'VentureVerse — Interactive Miniature Startup Campus',
  onSelectBuilding,
  compact = false,
}: MiniatureCampusSceneProps) {
  const { reducedMotion, disable3D } = useAccessibility();
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [hovered, setHovered] = useState<CampusBuilding | null>(null);
  const [selected, setSelected] = useState<CampusBuilding | null>(null);
  const [webglOk, setWebglOk] = useState<boolean>(() => isWebGLAvailable());
  const [showAccessibleGrid, setShowAccessibleGrid] = useState(false);

  const useFallback = disable3D || !webglOk || showAccessibleGrid;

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
    scene.background = new THREE.Color(dayMode ? '#1e3a5f' : '#071c20');
    scene.fog = new THREE.FogExp2(dayMode ? '#1e3a5f' : '#071c20', 0.018);
    applyArchitecturalLighting(scene, dayMode ? 'twilight' : 'night');
    if (dayMode) {
      scene.add(new THREE.AmbientLight('#f1f5f9', 0.65));
    }

    const width = container.clientWidth || 720;
    const h = container.clientHeight || height;
    const camera = new THREE.PerspectiveCamera(36, width / h, 0.1, 120);
    camera.position.set(11.5, 9.5, 11.8);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.minDistance = 7.5;
    controls.maxDistance = 24;
    controls.maxPolarAngle = Math.PI / 2.25;
    controls.autoRotate = !reducedMotion;
    controls.autoRotateSpeed = 0.35;
    controls.target.set(0, 1.0, 0);

    // Grounded Architectural Miniature Campus Plinth + Plaza Texture
    const groundTex = createCampusGroundTexture();
    const campusBase = new THREE.Mesh(
      new THREE.BoxGeometry(13.6, 0.45, 13.6),
      new THREE.MeshStandardMaterial({ color: '#0b132b', roughness: 0.78, metalness: 0.2 }),
    );
    campusBase.position.y = -0.24;
    campusBase.receiveShadow = true;
    scene.add(campusBase);

    const plazaSurface = new THREE.Mesh(
      new THREE.PlaneGeometry(13.2, 13.2),
      new THREE.MeshStandardMaterial({
        map: groundTex ?? undefined,
        color: '#e2e8f0',
        roughness: 0.72,
        metalness: 0.1,
      }),
    );
    plazaSurface.rotation.x = -Math.PI / 2;
    plazaSurface.position.y = 0.005;
    plazaSurface.receiveShadow = true;
    scene.add(plazaSurface);

    // Subtle Architectural Trees along the plaza
    const trunkMat = new THREE.MeshStandardMaterial({ color: '#452c1e', roughness: 0.9 });
    const leafMat = new THREE.MeshStandardMaterial({ color: '#166534', roughness: 0.8 });
    const treeCoords: [number, number][] = [
      [-1.7, -1.7],
      [1.7, -1.7],
      [-1.7, 1.7],
      [1.7, 1.7],
      [-5.1, 0],
      [5.1, 0],
    ];
    for (const [tx, tz] of treeCoords) {
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 0.32, 6), trunkMat);
      trunk.position.set(tx, 0.16, tz);
      const canopy = new THREE.Mesh(new THREE.SphereGeometry(0.28, 10, 8), leafMat);
      canopy.position.set(tx, 0.45, tz);
      canopy.castShadow = true;
      scene.add(trunk, canopy);
    }

    // Build Architectural Miniature Buildings
    const interactables: THREE.Mesh[] = [];
    const roofBeacons: { mesh: THREE.Mesh; baseY: number; phase: number }[] = [];
    const darkRoofMat = new THREE.MeshStandardMaterial({
      color: '#1e293b',
      roughness: 0.42,
      metalness: 0.65,
    });

    buildings.forEach((b, idx) => {
      const [bx, , bz] = b.position;
      const [bw, bh, bd] = b.size;
      const group = new THREE.Group();
      group.position.set(bx, 0, bz);

      // Architectural podium step
      const podium = new THREE.Mesh(
        new THREE.BoxGeometry(bw + 0.32, 0.14, bd + 0.32),
        new THREE.MeshStandardMaterial({ color: '#1e293b', roughness: 0.6 }),
      );
      podium.position.y = 0.07;
      podium.receiveShadow = true;
      group.add(podium);

      // Illuminated window facade
      const winTex = createWindowGridTexture({
        rows: Math.max(3, Math.round(bh * 2)),
        cols: Math.max(3, Math.round(bw * 2)),
        litWarm: '#fde68a',
        litCool: b.color,
        litProbability: b.unlocked === false ? 0.15 : 0.72,
        seed: idx * 31 + 11,
      });
      const facadeMat = new THREE.MeshStandardMaterial({
        color: b.unlocked === false ? '#475569' : '#e2e8f0',
        map: winTex ?? undefined,
        emissive: b.color,
        emissiveMap: winTex ?? undefined,
        emissiveIntensity: b.unlocked === false ? 0.08 : 0.35,
        roughness: 0.28,
        metalness: 0.48,
      });

      const body = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, bd), [
        facadeMat,
        facadeMat,
        darkRoofMat,
        darkRoofMat,
        facadeMat,
        facadeMat,
      ]);
      body.position.y = 0.14 + bh / 2;
      body.castShadow = true;
      body.receiveShadow = true;
      body.userData = { building: b };
      group.add(body);
      interactables.push(body);

      // Roofline LED accent strip
      const statusHex =
        b.status === 'critical'
          ? '#ff647c'
          : b.status === 'warning'
            ? '#20d6c9'
            : b.color;
      const stripMat = new THREE.MeshStandardMaterial({
        color: statusHex,
        emissive: statusHex,
        emissiveIntensity: b.unlocked === false ? 0.15 : 0.85,
        roughness: 0.2,
      });
      const roofTrim = new THREE.Mesh(new THREE.BoxGeometry(bw + 0.08, 0.07, bd + 0.08), stripMat);
      roofTrim.position.y = 0.14 + bh + 0.035;
      group.add(roofTrim);

      // Industry-aware architectural roof feature on Operations building
      if (b.id === 'operations') {
        if (industryCode === 'agritech') {
          const dome = new THREE.Mesh(
            new THREE.SphereGeometry(bw * 0.38, 14, 10, 0, Math.PI * 2, 0, Math.PI / 2),
            new THREE.MeshStandardMaterial({
              color: '#34d399',
              transparent: true,
              opacity: 0.55,
              roughness: 0.15,
            }),
          );
          dome.position.y = 0.18 + bh;
          group.add(dome);
        } else if (industryCode === 'saas' || industryCode === 'fintech') {
          const coolingUnit = new THREE.Mesh(new THREE.BoxGeometry(bw * 0.6, 0.28, bd * 0.5), darkRoofMat);
          coolingUnit.position.y = 0.28 + bh;
          group.add(coolingUnit);
        } else {
          const awning = new THREE.Mesh(
            new THREE.BoxGeometry(bw + 0.22, 0.12, 0.45),
            new THREE.MeshStandardMaterial({ color: '#20d6c9', roughness: 0.5 }),
          );
          awning.position.set(0, 0.72, bd / 2 + 0.2);
          group.add(awning);
        }
      }

      // Rooftop glass penthouse on HQ (scales dynamically with shared hqTier 1..5!)
      if (b.id === 'hq') {
        const tierHeight = 0.45 + Math.max(0, hqTier - 1) * 0.28;
        const penthouse = new THREE.Mesh(
          new THREE.BoxGeometry(bw * 0.65, tierHeight, bd * 0.65),
          new THREE.MeshStandardMaterial({
            color: '#93c5fd',
            emissive: b.color,
            emissiveIntensity: 0.45,
            roughness: 0.2,
            metalness: 0.6,
          }),
        );
        penthouse.position.y = 0.14 + bh + tierHeight / 2 + 0.04;
        group.add(penthouse);
      }

      // Floating subtle status beacon above rooftop
      const beacon = new THREE.Mesh(
        new THREE.OctahedronGeometry(0.14, 0),
        new THREE.MeshStandardMaterial({
          color: statusHex,
          emissive: statusHex,
          emissiveIntensity: 1.0,
        }),
      );
      beacon.position.y = 0.14 + bh + (b.id === 'hq' ? 0.88 : 0.44);
      group.add(beacon);
      roofBeacons.push({ mesh: beacon, baseY: beacon.position.y, phase: idx * 0.8 });

      scene.add(group);
    });

    // Two Miniature Vehicles cruising the campus perimeter road
    const vehicles: { mesh: THREE.Group; phase: number; speed: number }[] = [];
    const vehicleColors = ['#38e8da', '#20d6c9'];
    vehicleColors.forEach((col, i) => {
      const car = new THREE.Group();
      const ch = new THREE.Mesh(
        new THREE.BoxGeometry(0.42, 0.15, 0.24),
        new THREE.MeshStandardMaterial({ color: col, metalness: 0.5, roughness: 0.3 }),
      );
      ch.position.y = 0.09;
      car.add(ch);
      scene.add(car);
      vehicles.push({ mesh: car, phase: i * Math.PI, speed: 0.36 + i * 0.08 });
    });

    // Raycasting for Hover & Click
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();

    const getHit = (e: PointerEvent): CampusBuilding | null => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(interactables, false);
      const firstHit = hits[0];
      if (firstHit) {
        return (firstHit.object.userData as { building?: CampusBuilding }).building ?? null;
      }
      return null;
    };

    const onMove = (e: PointerEvent) => {
      const hit = getHit(e);
      setHovered(hit);
      renderer.domElement.style.cursor = hit ? 'pointer' : 'grab';
    };

    const onClick = (e: PointerEvent) => {
      const hit = getHit(e);
      if (hit) {
        setSelected(hit);
        onSelectBuilding?.(hit);
      }
    };

    renderer.domElement.addEventListener('pointermove', onMove);
    renderer.domElement.addEventListener('click', onClick);

    const clock = new THREE.Clock();
    let rafId = 0;

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const elapsed = clock.getElapsedTime();

      if (!reducedMotion) {
        for (const rb of roofBeacons) {
          rb.mesh.position.y = rb.baseY + Math.sin(elapsed * 2.1 + rb.phase) * 0.07;
          rb.mesh.rotation.y = elapsed * 1.1;
        }
        // Perimeter square loop for vehicles (radius ~5.65)
        for (const v of vehicles) {
          const t = ((elapsed * v.speed + v.phase) % 4 + 4) % 4;
          const r = 5.65;
          if (t < 1) {
            v.mesh.position.set(-r + t * 2 * r, 0.02, r);
            v.mesh.rotation.y = 0;
          } else if (t < 2) {
            v.mesh.position.set(r, 0.02, r - (t - 1) * 2 * r);
            v.mesh.rotation.y = Math.PI / 2;
          } else if (t < 3) {
            v.mesh.position.set(r - (t - 2) * 2 * r, 0.02, -r);
            v.mesh.rotation.y = Math.PI;
          } else {
            v.mesh.position.set(-r, 0.02, -r + (t - 3) * 2 * r);
            v.mesh.rotation.y = -Math.PI / 2;
          }
        }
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
      renderer.domElement.removeEventListener('pointermove', onMove);
      renderer.domElement.removeEventListener('click', onClick);
      controls.dispose();
      disposeThreeResources(scene, renderer);
    };
  }, [buildings, industryCode, hqTier, dayMode, height, reducedMotion, useFallback, onSelectBuilding]);

  const activeCard = hovered || selected;

  return (
    <div className="overflow-hidden rounded-3xl border border-white/10 bg-[#071c20]">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 bg-[#111A2E]/90 px-4 py-2.5">
        <div className="flex items-center gap-2">
          <Building2 className="h-4 w-4 text-[#20d6c9]" />
          <span className="text-xs font-bold text-[#f3fafc]">{title}</span>
        </div>
        <div className="flex items-center gap-2">
          {!compact ? (
            <span className="hidden text-[11px] text-[#b7ccd1] sm:inline">
              Drag to orbit · Scroll to zoom · Click any building
            </span>
          ) : null}
          <button
            type="button"
            onClick={() => setShowAccessibleGrid((v) => !v)}
            className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-white/5 px-2.5 py-1 text-[11px] font-medium text-[#CBD5E1] hover:border-[#38e8da]/40 hover:text-[#f3fafc]"
          >
            {useFallback ? <Box className="h-3 w-3" /> : <Eye className="h-3 w-3" />}
            <span>{useFallback ? '3D Miniature' : '2D Directory'}</span>
          </button>
        </div>
      </div>

      {useFallback ? (
        <div className="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3" style={{ minHeight: Math.min(height, 300) }}>
          {buildings.map((b) => (
            <button
              key={b.id}
              type="button"
              onClick={() => {
                setSelected(b);
                onSelectBuilding?.(b);
              }}
              className="rounded-2xl border border-white/10 bg-[#111A2E]/90 p-3.5 text-left transition hover:border-[#38e8da]/50"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold text-[#f3fafc]">{b.name}</span>
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ backgroundColor: b.color }}
                  aria-hidden="true"
                />
              </div>
              <p className="mt-0.5 text-[11px] font-medium text-[#38e8da]">{b.department}</p>
              <p className="mt-1 text-[11px] text-[#b7ccd1]">{b.subtitle}</p>
              {b.metricValue ? (
                <p className="mt-2 text-xs font-semibold text-[#f3fafc]">
                  {b.metricLabel}: {b.metricValue}
                </p>
              ) : null}
            </button>
          ))}
        </div>
      ) : (
        <div className="relative" style={{ height }}>
          <div ref={mountRef} className="h-full w-full" aria-label={title} />

          {/* Floating Glass Building Inspector Overlay */}
          {activeCard ? (
            <div className="pointer-events-none absolute bottom-3 left-3 max-w-xs rounded-2xl border border-[#38e8da]/35 bg-[#071c20]/90 p-3.5 backdrop-blur-md">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold text-[#f3fafc]">{activeCard.name}</span>
                <Badge variant={activeCard.status === 'critical' ? 'rose' : activeCard.status === 'warning' ? 'amber' : 'emerald'}>
                  {activeCard.department}
                </Badge>
              </div>
              <p className="mt-1 text-[11px] text-[#CBD5E1]">{activeCard.subtitle}</p>
              {activeCard.metricValue ? (
                <p className="mt-1.5 text-xs font-semibold text-[#20d6c9]">
                  {activeCard.metricLabel}: {activeCard.metricValue}
                </p>
              ) : null}
            </div>
          ) : (
            <div className="pointer-events-none absolute bottom-3 left-3 flex items-center gap-1.5 rounded-xl border border-white/10 bg-[#071c20]/80 px-3 py-1.5 text-[11px] text-[#b7ccd1] backdrop-blur-md">
              <RotateCw className="h-3 w-3 text-[#38e8da]" />
              <span>Hover or click any building to inspect & enter</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
