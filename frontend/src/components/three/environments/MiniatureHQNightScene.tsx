import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { Building2 } from 'lucide-react';
import { useAccessibility } from '../../../context/AccessibilityContext';
import {
  applyArchitecturalLighting,
  configureRenderer,
  createWindowGridTexture,
  disposeThreeResources,
  isWebGLAvailable,
} from '../core/sceneUtils';
import { createArticulatedMiniatureFigure } from '../characters/CharacterSystem';

interface MiniatureHQNightSceneProps {
  mode?: 'login' | 'register';
  height?: number;
  className?: string;
}

export function MiniatureHQNightScene({
  mode = 'login',
  height = 420,
  className = '',
}: MiniatureHQNightSceneProps) {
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
      renderer = configureRenderer(container, 1.75);
    } catch {
      setWebglOk(false);
      return;
    }

    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2('#080e1e', 0.036);
    applyArchitecturalLighting(scene, 'night');

    const width = container.clientWidth || 640;
    const h = container.clientHeight || height;
    const camera = new THREE.PerspectiveCamera(38, width / h, 0.1, 100);
    camera.position.set(8.5, 6.4, 9.2);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.enablePan = false;
    controls.minDistance = 6;
    controls.maxDistance = 16;
    controls.maxPolarAngle = Math.PI / 2.25;
    controls.autoRotate = !reducedMotion;
    controls.autoRotateSpeed = 0.35;
    controls.target.set(0, 1.6, 0);

    // Urban Architectural Block Base
    const basePlinth = new THREE.Mesh(
      new THREE.BoxGeometry(11.4, 0.45, 11.4),
      new THREE.MeshStandardMaterial({ color: '#0b132b', roughness: 0.78, metalness: 0.2 }),
    );
    basePlinth.position.y = -0.22;
    basePlinth.receiveShadow = true;
    scene.add(basePlinth);

    // Road Asphalt Perimeter
    const roadMat = new THREE.MeshStandardMaterial({ color: '#141e33', roughness: 0.85 });
    const roadFront = new THREE.Mesh(new THREE.BoxGeometry(11.2, 0.04, 1.6), roadMat);
    roadFront.position.set(0, 0.02, 4.4);
    roadFront.receiveShadow = true;
    const roadSide = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.04, 11.2), roadMat);
    roadSide.position.set(4.4, 0.02, 0);
    roadSide.receiveShadow = true;
    scene.add(roadFront, roadSide);

    // Central Illuminated Plaza Deck
    const plaza = new THREE.Mesh(
      new THREE.BoxGeometry(7.8, 0.12, 7.8),
      new THREE.MeshStandardMaterial({ color: '#1a2640', roughness: 0.65, metalness: 0.15 }),
    );
    plaza.position.set(-0.5, 0.06, -0.5);
    plaza.receiveShadow = true;
    scene.add(plaza);

    // Main Startup HQ Glass Tower
    const hqTexture = createWindowGridTexture({
      rows: 7,
      cols: 5,
      litWarm: '#fcd34d',
      litCool: '#38bdf8',
      litProbability: 0.74,
      seed: mode === 'register' ? 99 : 42,
    });
    const hqSideMat = new THREE.MeshStandardMaterial({
      color: '#cbd5e1',
      map: hqTexture ?? undefined,
      emissive: '#fbbf24',
      emissiveMap: hqTexture ?? undefined,
      emissiveIntensity: 0.55,
      roughness: 0.25,
      metalness: 0.55,
    });
    const darkSteelMat = new THREE.MeshStandardMaterial({
      color: '#1e293b',
      roughness: 0.4,
      metalness: 0.7,
    });
    const emeraldAccentMat = new THREE.MeshStandardMaterial({
      color: '#10b981',
      emissive: '#10b981',
      emissiveIntensity: 0.75,
      roughness: 0.2,
    });

    const mainTower = new THREE.Mesh(new THREE.BoxGeometry(3.2, 4.6, 2.8), [
      hqSideMat,
      hqSideMat,
      darkSteelMat,
      darkSteelMat,
      hqSideMat,
      hqSideMat,
    ]);
    mainTower.position.set(-0.6, 2.42, -0.6);
    mainTower.castShadow = true;
    mainTower.receiveShadow = true;
    scene.add(mainTower);

    // Architectural Rooftop Crown + Beacon
    const roofPavilion = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.48, 2.0), darkSteelMat);
    roofPavilion.position.set(-0.6, 4.96, -0.6);
    scene.add(roofPavilion);

    const roofGlowStrip = new THREE.Mesh(new THREE.BoxGeometry(3.26, 0.09, 2.86), emeraldAccentMat);
    roofGlowStrip.position.set(-0.6, 4.74, -0.6);
    scene.add(roofGlowStrip);

    // Warm Illuminated Glass Entrance Atrium
    const atriumGlass = new THREE.Mesh(
      new THREE.BoxGeometry(1.7, 0.95, 0.9),
      new THREE.MeshStandardMaterial({
        color: '#fef3c7',
        emissive: '#f59e0b',
        emissiveIntensity: 0.85,
        transparent: true,
        opacity: 0.82,
        roughness: 0.15,
      }),
    );
    atriumGlass.position.set(-0.6, 0.58, 1.15);
    scene.add(atriumGlass);

    // Adjacent Innovation Annex (Secondary Glass Wing)
    const annexTex = createWindowGridTexture({
      rows: 4,
      cols: 4,
      litWarm: '#fde68a',
      litCool: '#37d6c0',
      litProbability: 0.65,
      seed: 17,
    });
    const annexMat = new THREE.MeshStandardMaterial({
      color: '#cbd5e1',
      map: annexTex ?? undefined,
      emissive: '#37d6c0',
      emissiveMap: annexTex ?? undefined,
      emissiveIntensity: 0.45,
      roughness: 0.28,
      metalness: 0.5,
    });
    const annex = new THREE.Mesh(new THREE.BoxGeometry(2.1, 2.5, 2.0), [
      annexMat,
      annexMat,
      darkSteelMat,
      darkSteelMat,
      annexMat,
      annexMat,
    ]);
    annex.position.set(1.9, 1.38, -1.2);
    annex.castShadow = true;
    scene.add(annex);

    // Miniature Streetlamps
    const lampPositions: [number, number][] = [
      [-3.1, 3.2],
      [1.4, 3.2],
      [3.2, -1.4],
      [3.2, 2.2],
    ];
    const poleMat = new THREE.MeshStandardMaterial({ color: '#475569', metalness: 0.7 });
    const bulbMat = new THREE.MeshStandardMaterial({
      color: '#fef08a',
      emissive: '#fbbf24',
      emissiveIntensity: 1.6,
    });
    for (const [lx, lz] of lampPositions) {
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.04, 1.0, 8), poleMat);
      pole.position.set(lx, 0.55, lz);
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.08, 10, 10), bulbMat);
      bulb.position.set(lx, 1.08, lz);
      scene.add(pole, bulb);
    }

    // Miniature Landscaped Trees
    const trunkMat = new THREE.MeshStandardMaterial({ color: '#3f2e21', roughness: 0.9 });
    const foliageMat = new THREE.MeshStandardMaterial({ color: '#14532d', roughness: 0.85 });
    const treeCoords: [number, number][] = [
      [-3.3, 1.2],
      [-3.3, -2.5],
      [2.2, 1.9],
    ];
    for (const [tx, tz] of treeCoords) {
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 0.35, 8), trunkMat);
      trunk.position.set(tx, 0.28, tz);
      const canopy = new THREE.Mesh(new THREE.SphereGeometry(0.32, 12, 10), foliageMat);
      canopy.position.set(tx, 0.62, tz);
      canopy.castShadow = true;
      scene.add(trunk, canopy);
    }

    // Founder Figure at Entrance (arriving at HQ)
    const founder = createArticulatedMiniatureFigure('founder', { seated: false, scale: 0.72 });
    founder.group.position.set(-0.6, 0.12, 2.25);
    founder.group.rotation.y = Math.PI;
    founder.setAction(mode === 'register' ? 'Walk' : 'Idle');
    scene.add(founder.group);

    // Two Miniature Commuter Vehicles along the perimeter road
    const cars: { mesh: THREE.Group; axis: 'x' | 'z'; speed: number; offset: number }[] = [];
    const carConfigs: { color: string; axis: 'x' | 'z'; speed: number; offset: number }[] = [
      { color: '#38bdf8', axis: 'x', speed: 1.5, offset: -4 },
      { color: '#10b981', axis: 'z', speed: 1.25, offset: -3 },
    ];
    for (const cfg of carConfigs) {
      const car = new THREE.Group();
      const body = new THREE.Mesh(
        new THREE.BoxGeometry(0.55, 0.18, 0.28),
        new THREE.MeshStandardMaterial({ color: cfg.color, metalness: 0.5, roughness: 0.3 }),
      );
      body.position.y = 0.12;
      const cabin = new THREE.Mesh(
        new THREE.BoxGeometry(0.28, 0.12, 0.24),
        new THREE.MeshStandardMaterial({ color: '#0f172a', roughness: 0.2, metalness: 0.6 }),
      );
      cabin.position.set(-0.02, 0.24, 0);
      const headLight = new THREE.Mesh(
        new THREE.BoxGeometry(0.04, 0.06, 0.22),
        new THREE.MeshBasicMaterial({ color: '#fef9c3' }),
      );
      headLight.position.set(0.28, 0.12, 0);
      car.add(body, cabin, headLight);
      if (cfg.axis === 'z') {
        car.rotation.y = -Math.PI / 2;
      }
      scene.add(car);
      cars.push({ mesh: car, axis: cfg.axis, speed: cfg.speed, offset: cfg.offset });
    }

    const clock = new THREE.Clock();
    let rafId = 0;

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const delta = clock.getDelta();
      const elapsed = clock.getElapsedTime();

      if (!reducedMotion) {
        founder.update(elapsed, delta);
        if (mode === 'register') {
          founder.group.position.z = 2.45 - ((elapsed * 0.18) % 0.7);
        }
        for (const c of cars) {
          const span = ((elapsed * c.speed + c.offset + 5.2) % 10.4) - 5.2;
          if (c.axis === 'x') {
            c.mesh.position.set(span, 0.04, 4.4);
          } else {
            c.mesh.position.set(4.4, 0.04, span);
          }
        }
      }

      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    const handleResize = () => {
      if (!container) return;
      const nw = container.clientWidth || 640;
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
  }, [useFallback, reducedMotion, mode, height]);

  if (useFallback) {
    return (
      <div
        className={`flex flex-col items-center justify-center rounded-3xl border border-white/10 bg-gradient-to-br from-[#0B132B] via-[#111A2E] to-[#0B1020] p-8 text-center ${className}`}
        style={{ minHeight: height }}
      >
        <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#10B981]/15 text-[#39D9A5]">
          <Building2 className="h-7 w-7" />
        </div>
        <h3 className="mt-4 text-lg font-bold text-[#F5F7FF]">
          {mode === 'register'
            ? 'Your Miniature Startup Headquarters Awaits'
            : 'VentureVerse Startup Headquarters · Night View'}
        </h3>
        <p className="mt-1.5 max-w-sm text-xs text-[#9BA9C2]">
          Interactive 3D miniature HQ is paused in 2D accessibility mode. Enable 3D mode in the top bar anytime.
        </p>
      </div>
    );
  }

  return (
    <div
      className={`relative overflow-hidden rounded-3xl border border-white/10 bg-[#080E1E] ${className}`}
      style={{ height }}
    >
      <div ref={mountRef} className="h-full w-full" aria-label="Interactive 3D Nighttime Startup Headquarters" />
      <div className="pointer-events-none absolute inset-x-4 bottom-4 flex items-center justify-between gap-2">
        <div className="rounded-xl border border-white/10 bg-[#0B1020]/80 px-3 py-1.5 backdrop-blur-md">
          <p className="text-[11px] font-semibold text-[#39D9A5]">
            {mode === 'register' ? 'Founder Arrival · New Venture HQ' : 'VentureVerse HQ · Live Miniature'}
          </p>
          <p className="text-[10px] text-[#9BA9C2]">Drag to orbit · Scroll to zoom</p>
        </div>
      </div>
    </div>
  );
}
