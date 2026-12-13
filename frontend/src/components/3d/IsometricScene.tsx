import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { Box, Eye, RotateCw } from 'lucide-react';
import { useAccessibility } from '../../context/AccessibilityContext';
import { Badge } from '../ui/Primitives';

export interface SceneBuilding {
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
}

export const DEFAULT_STARTUP_BUILDINGS: SceneBuilding[] = [
  {
    id: 'hq',
    name: 'QuickBite HQ',
    department: 'Strategy & Leadership',
    subtitle: 'Central startup command & capital allocation',
    color: '#8B7CFF',
    position: [0, 0, 0],
    size: [2.2, 3.0, 2.2],
  },
  {
    id: 'marketing',
    name: 'Marketing Arena',
    department: 'Marketing',
    subtitle: '₹1,00,000 multi-channel demand & CAC engine',
    color: '#37D6C0',
    position: [-3.4, 0, -1.6],
    size: [1.8, 2.1, 1.8],
  },
  {
    id: 'finance',
    name: 'Finance Control',
    department: 'Finance',
    subtitle: 'Cash runway, Decimal revenue & break-even',
    color: '#39D9A5',
    position: [3.4, 0, -1.5],
    size: [1.8, 2.3, 1.8],
  },
  {
    id: 'operations',
    name: 'Operations Hub',
    department: 'Operations',
    subtitle: 'Bengaluru fleet capacity & order fulfilment',
    color: '#F6B94B',
    position: [-3.2, 0, 2.4],
    size: [2.0, 1.8, 1.8],
  },
  {
    id: 'hr',
    name: 'People & Culture',
    department: 'HR',
    subtitle: 'Team capacity, morale & productivity',
    color: '#F472B6',
    position: [3.2, 0, 2.4],
    size: [1.7, 1.9, 1.7],
  },
  {
    id: 'technology',
    name: 'Tech & AI Pavilion',
    department: 'Technology',
    subtitle: 'Platform reliability & Gemini AI mentors',
    color: '#A78BFA',
    position: [0, 0, -3.7],
    size: [1.9, 2.5, 1.7],
  },
];

function isWebGLAvailable(): boolean {
  try {
    const canvas = document.createElement('canvas');
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext('webgl2') || canvas.getContext('webgl')),
    );
  } catch {
    return false;
  }
}

export function IsometricScene({
  buildings = DEFAULT_STARTUP_BUILDINGS,
  height = 380,
  title = 'Interactive 3D QuickBite Startup Environment',
  onSelectBuilding,
  compact = false,
}: {
  buildings?: SceneBuilding[];
  height?: number;
  title?: string;
  onSelectBuilding?: (building: SceneBuilding) => void;
  compact?: boolean;
}) {
  const { reducedMotion, disable3D } = useAccessibility();
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [hovered, setHovered] = useState<SceneBuilding | null>(null);
  const [selected, setSelected] = useState<SceneBuilding | null>(null);
  const [webglOk, setWebglOk] = useState<boolean>(() =>
    typeof window !== 'undefined' ? isWebGLAvailable() : false,
  );
  const [showAccessibleGrid, setShowAccessibleGrid] = useState(false);

  const useFallback = disable3D || !webglOk || showAccessibleGrid;

  useEffect(() => {
    if (useFallback) return;
    const container = mountRef.current;
    if (!container) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    } catch {
      setWebglOk(false);
      return;
    }

    const width = container.clientWidth || 640;
    const h = container.clientHeight || height;
    renderer.setSize(width, h);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x0b1020, 0.032);

    const camera = new THREE.PerspectiveCamera(40, width / h, 0.1, 100);
    camera.position.set(9.5, 8.2, 9.8);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.maxPolarAngle = Math.PI / 2.2;
    controls.minDistance = 6;
    controls.maxDistance = 19;
    controls.autoRotate = !reducedMotion;
    controls.autoRotateSpeed = 0.55;

    // Atmospheric lighting
    const ambient = new THREE.AmbientLight(0xc7d2fe, 0.75);
    scene.add(ambient);

    const keyLight = new THREE.DirectionalLight(0x8b7cff, 1.35);
    keyLight.position.set(10, 14, 8);
    keyLight.castShadow = true;
    scene.add(keyLight);

    const fillLight = new THREE.PointLight(0x37d6c0, 1.1, 28);
    fillLight.position.set(-8, 6, -6);
    scene.add(fillLight);

    // Base isometric platform & subtle grid
    const platformGeo = new THREE.BoxGeometry(11.6, 0.35, 11.6);
    const platformMat = new THREE.MeshStandardMaterial({
      color: 0x111a2e,
      roughness: 0.75,
      metalness: 0.25,
    });
    const platform = new THREE.Mesh(platformGeo, platformMat);
    platform.position.y = -0.18;
    platform.receiveShadow = true;
    scene.add(platform);

    const grid = new THREE.GridHelper(11.4, 14, 0x37d6c0, 0x1e293b);
    grid.position.y = 0.01;
    scene.add(grid);

    // Subtle floating data particles
    const particleCount = compact ? 40 : 80;
    const pPositions = new Float32Array(particleCount * 3);
    for (let i = 0; i < particleCount; i++) {
      pPositions[i * 3] = (Math.random() - 0.5) * 14;
      pPositions[i * 3 + 1] = Math.random() * 5 + 0.5;
      pPositions[i * 3 + 2] = (Math.random() - 0.5) * 14;
    }
    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute('position', new THREE.BufferAttribute(pPositions, 3));
    const pMat = new THREE.PointsMaterial({
      color: 0x8b7cff,
      size: 0.09,
      transparent: true,
      opacity: 0.55,
    });
    const particles = new THREE.Points(pGeo, pMat);
    scene.add(particles);

    // Build interactive low-poly department structures
    const interactiveMeshes: THREE.Mesh[] = [];
    const beacons: THREE.Mesh[] = [];

    for (const b of buildings) {
      const [bw, bh, bd] = b.size;
      const [px, py, pz] = b.position;
      const baseColor = new THREE.Color(b.color);

      const bodyGeo = new THREE.BoxGeometry(bw, bh, bd);
      const bodyMat = new THREE.MeshStandardMaterial({
        color: 0x18243a,
        emissive: baseColor,
        emissiveIntensity: 0.16,
        roughness: 0.38,
        metalness: 0.45,
      });
      const mesh = new THREE.Mesh(bodyGeo, bodyMat);
      mesh.position.set(px, py + bh / 2, pz);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.userData = { building: b };
      scene.add(mesh);
      interactiveMeshes.push(mesh);

      // Glowing rooftop accent cap
      const capGeo = new THREE.BoxGeometry(bw * 0.86, 0.12, bd * 0.86);
      const capColor =
        b.status === 'critical'
          ? 0xff647c
          : b.status === 'warning'
            ? 0xf6b94b
            : baseColor.getHex();
      const capMat = new THREE.MeshStandardMaterial({
        color: capColor,
        emissive: capColor,
        emissiveIntensity: 0.85,
        roughness: 0.2,
      });
      const cap = new THREE.Mesh(capGeo, capMat);
      cap.position.set(px, py + bh + 0.08, pz);
      scene.add(cap);
      beacons.push(cap);

      // Subtle glowing connecting road to HQ
      if (b.id !== 'hq') {
        const lineGeo = new THREE.BufferGeometry().setFromPoints([
          new THREE.Vector3(0, 0.05, 0),
          new THREE.Vector3(px, 0.05, pz),
        ]);
        const lineMat = new THREE.LineBasicMaterial({
          color: baseColor,
          transparent: true,
          opacity: 0.35,
        });
        scene.add(new THREE.Line(lineGeo, lineMat));
      }
    }

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let currentHoverMesh: THREE.Mesh | null = null;

    function updatePointer(ev: PointerEvent) {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
    }

    function handlePointerMove(ev: PointerEvent) {
      updatePointer(ev);
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(interactiveMeshes, false);
      const hitMesh = (hits[0]?.object as THREE.Mesh | undefined) ?? null;

      if (currentHoverMesh && currentHoverMesh !== hitMesh) {
        const mat = currentHoverMesh.material as THREE.MeshStandardMaterial;
        mat.emissiveIntensity = 0.16;
        currentHoverMesh.scale.set(1, 1, 1);
      }

      if (hitMesh) {
        currentHoverMesh = hitMesh;
        const mat = hitMesh.material as THREE.MeshStandardMaterial;
        mat.emissiveIntensity = 0.55;
        hitMesh.scale.set(1.04, 1.04, 1.04);
        renderer.domElement.style.cursor = 'pointer';
        setHovered(hitMesh.userData.building as SceneBuilding);
      } else {
        currentHoverMesh = null;
        renderer.domElement.style.cursor = 'grab';
        setHovered(null);
      }
    }

    function handleClick(ev: PointerEvent) {
      updatePointer(ev);
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(interactiveMeshes, false);
      const hitMesh = hits[0]?.object as THREE.Mesh | undefined;
      if (hitMesh?.userData?.building) {
        const b = hitMesh.userData.building as SceneBuilding;
        setSelected(b);
        onSelectBuilding?.(b);
      }
    }

    renderer.domElement.addEventListener('pointermove', handlePointerMove);
    renderer.domElement.addEventListener('click', handleClick);

    const handleResize = () => {
      if (!container) return;
      const w = container.clientWidth || 640;
      const nh = container.clientHeight || height;
      camera.aspect = w / nh;
      camera.updateProjectionMatrix();
      renderer.setSize(w, nh);
    };
    window.addEventListener('resize', handleResize);

    let rafId = 0;
    const clock = new THREE.Clock();
    const animate = () => {
      rafId = window.requestAnimationFrame(animate);
      const elapsed = clock.getElapsedTime();
      if (!reducedMotion) {
        particles.rotation.y = elapsed * 0.04;
        beacons.forEach((b, idx) => {
          const mat = b.material as THREE.MeshStandardMaterial;
          mat.emissiveIntensity = 0.65 + Math.sin(elapsed * 2 + idx) * 0.25;
        });
      }
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener('resize', handleResize);
      renderer.domElement.removeEventListener('pointermove', handlePointerMove);
      renderer.domElement.removeEventListener('click', handleClick);
      controls.dispose();
      renderer.dispose();
    };
  }, [buildings, compact, height, onSelectBuilding, reducedMotion, useFallback]);

  return (
    <div className="vv-glass-elevated relative overflow-hidden rounded-2xl">
      {/* Header Overlay */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 px-4 py-2.5">
        <div className="flex items-center gap-2">
          <Box className="h-4 w-4 text-[#8B7CFF]" />
          <span className="text-xs font-semibold text-[#F5F7FF]">{title}</span>
        </div>
        <div className="flex items-center gap-2">
          {!useFallback ? (
            <span className="hidden items-center gap-1 text-[11px] text-[#9BA9C2] sm:inline-flex">
              <RotateCw className="h-3 w-3 text-[#37D6C0]" />
              Drag to rotate · Scroll to zoom · Click building
            </span>
          ) : null}
          <button
            type="button"
            onClick={() => setShowAccessibleGrid((v) => !v)}
            className="inline-flex items-center gap-1 rounded-lg bg-white/5 px-2.5 py-1 text-[11px] font-medium text-[#9BA9C2] ring-1 ring-white/10 hover:bg-white/10 hover:text-[#F5F7FF]"
          >
            <Eye className="h-3 w-3" />
            <span>{useFallback ? '3D View' : 'Accessible Grid'}</span>
          </button>
        </div>
      </div>

      {useFallback ? (
        /* Accessible Non-3D / Reduced-Motion / Mobile Fallback */
        <div className="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
          {buildings.map((b) => (
            <button
              key={b.id}
              type="button"
              onClick={() => {
                setSelected(b);
                onSelectBuilding?.(b);
              }}
              className="group rounded-xl border border-white/10 bg-[#111A2E]/90 p-3.5 text-left transition-all hover:border-[#8B7CFF]/60 hover:bg-[#18243A]"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-bold text-[#F5F7FF]">{b.name}</span>
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ backgroundColor: b.color }}
                />
              </div>
              <p className="mt-0.5 text-[11px] font-medium text-[#37D6C0]">{b.department}</p>
              <p className="mt-1.5 text-xs text-[#9BA9C2]">{b.subtitle}</p>
              {b.metricLabel && b.metricValue ? (
                <p className="mt-2 text-xs font-semibold text-[#F5F7FF]">
                  {b.metricLabel}: <span className="text-[#39D9A5]">{b.metricValue}</span>
                </p>
              ) : null}
            </button>
          ))}
        </div>
      ) : (
        <div className="relative" style={{ height }}>
          <div ref={mountRef} className="h-full w-full" aria-label={title} />

          {/* Floating Tooltip on Hover / Selection */}
          {hovered || selected ? (
            <div className="pointer-events-none absolute bottom-3 left-3 right-3 sm:right-auto sm:max-w-xs">
              <div className="vv-glass-elevated rounded-xl p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-[#F5F7FF]">
                    {(hovered || selected)!.name}
                  </span>
                  <Badge variant="teal">{(hovered || selected)!.department}</Badge>
                </div>
                <p className="mt-1 text-xs text-[#9BA9C2]">{(hovered || selected)!.subtitle}</p>
                {(hovered || selected)!.metricLabel && (hovered || selected)!.metricValue ? (
                  <p className="mt-2 text-xs font-semibold text-[#39D9A5]">
                    {(hovered || selected)!.metricLabel}: {(hovered || selected)!.metricValue}
                  </p>
                ) : null}
              </div>
            </div>
          ) : null}
        </div>
      )}
    </div>
  );
}
