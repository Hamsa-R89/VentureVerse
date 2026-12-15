import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import {
  applyArchitecturalLighting,
  configureRenderer,
  createWindowGridTexture,
  disposeThreeResources,
  isWebGLAvailable,
} from '../../components/three/core/sceneUtils';
import { createArticulatedMiniatureFigure } from '../../components/three/characters/CharacterSystem';
import { soundEngine } from '../audio/soundEngine';
import type { HQTheme, WorldBuildingState } from '../../api/game';
import { CITY_BOUND, StartupCityController, type CityPlayerState } from './cityEngine';

const HQ_THEME_HEX: Record<HQTheme, string> = {
  emerald: '#10b981',
  cyan: '#38e8da',
  violet: '#20d6c9',
  gold: '#38e8da',
};

interface StartupCityCanvasProps {
  buildings: WorldBuildingState[];
  hqTier: number;
  hqTheme: HQTheme;
  dayMode: boolean;
  paused: boolean;
  virtualInputRef: React.MutableRefObject<{ forward: number; right: number; sprint: boolean }>;
  controllerRef: React.MutableRefObject<StartupCityController>;
  onPlayerUpdate: (player: CityPlayerState) => void;
  onInteractBuilding: (building: WorldBuildingState) => void;
  onTogglePause: () => void;
}

export function StartupCityCanvas({
  buildings,
  hqTier,
  hqTheme,
  dayMode,
  paused,
  virtualInputRef,
  controllerRef,
  onPlayerUpdate,
  onInteractBuilding,
  onTogglePause,
}: StartupCityCanvasProps) {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [webglOk, setWebglOk] = useState<boolean>(() => isWebGLAvailable());

  const buildingsRef = useRef(buildings);
  const pausedRef = useRef(paused);
  const onPlayerUpdateRef = useRef(onPlayerUpdate);
  const onInteractRef = useRef(onInteractBuilding);
  const onPauseRef = useRef(onTogglePause);

  buildingsRef.current = buildings;
  pausedRef.current = paused;
  onPlayerUpdateRef.current = onPlayerUpdate;
  onInteractRef.current = onInteractBuilding;
  onPauseRef.current = onTogglePause;

  useEffect(() => {
    controllerRef.current.updateBuildings(buildings);
  }, [buildings, controllerRef]);

  useEffect(() => {
    if (!webglOk) return;
    const container = mountRef.current;
    if (!container) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = configureRenderer(container, 1.6);
    } catch {
      setWebglOk(false);
      return;
    }

    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(dayMode ? '#1e3a5f' : '#080e1f');
    scene.fog = new THREE.FogExp2(dayMode ? '#1e3a5f' : '#080e1f', 0.011);
    applyArchitecturalLighting(scene, dayMode ? 'twilight' : 'night');
    if (dayMode) {
      scene.add(new THREE.AmbientLight('#e2e8f0', 0.65));
    }

    const width = container.clientWidth || 1024;
    const height = container.clientHeight || 580;
    const camera = new THREE.PerspectiveCamera(50, width / height, 0.1, 160);

    // City Ground Plaza + Cross Avenues
    const ground = new THREE.Mesh(
      new THREE.PlaneGeometry(CITY_BOUND * 2 + 12, CITY_BOUND * 2 + 12),
      new THREE.MeshStandardMaterial({ color: dayMode ? '#1f2937' : '#0d1526', roughness: 0.85 }),
    );
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    scene.add(ground);

    const roadMat = new THREE.MeshStandardMaterial({ color: '#172033', roughness: 0.8 });
    const roadNS = new THREE.Mesh(new THREE.PlaneGeometry(7.2, CITY_BOUND * 2), roadMat);
    roadNS.rotation.x = -Math.PI / 2;
    roadNS.position.y = 0.015;
    const roadEW = new THREE.Mesh(new THREE.PlaneGeometry(CITY_BOUND * 2, 7.2), roadMat);
    roadEW.rotation.x = -Math.PI / 2;
    roadEW.position.y = 0.016;
    scene.add(roadNS, roadEW);

    // Subtle Grid Helper for spatial depth
    const grid = new THREE.GridHelper(CITY_BOUND * 2, 34, '#38e8da', '#1e293b');
    grid.position.y = 0.02;
    scene.add(grid);

    // Build All 10 Interactive Startup City Buildings
    const darkRoofMat = new THREE.MeshStandardMaterial({ color: '#1e293b', metalness: 0.6, roughness: 0.4 });
    const ringMap = new Map<string, THREE.Mesh>();
    const beacons: { mesh: THREE.Mesh; baseY: number; phase: number }[] = [];

    buildings.forEach((b, idx) => {
      const [bx, , bz] = b.position;
      const isHq = b.id === 'hq';
      const bw = isHq ? 5.2 : 4.2;
      const bd = isHq ? 5.2 : 4.2;
      const bh = isHq ? 5.2 + hqTier * 1.35 : b.unlocked ? 4.4 + (idx % 3) * 1.4 : 3.4;
      const accent = isHq ? HQ_THEME_HEX[hqTheme] : b.color;

      const group = new THREE.Group();
      group.position.set(bx, 0, bz);

      const winTex = createWindowGridTexture({
        rows: Math.max(4, Math.round(bh)),
        cols: 4,
        litWarm: '#fde68a',
        litCool: accent,
        litProbability: b.unlocked ? 0.75 : 0.14,
        seed: idx * 19 + 7,
      });
      const sideMat = new THREE.MeshStandardMaterial({
        color: b.unlocked ? '#e2e8f0' : '#475569',
        map: winTex ?? undefined,
        emissive: accent,
        emissiveMap: winTex ?? undefined,
        emissiveIntensity: b.unlocked ? 0.42 : 0.08,
        roughness: 0.28,
        metalness: 0.48,
      });

      const body = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, bd), [
        sideMat,
        sideMat,
        darkRoofMat,
        darkRoofMat,
        sideMat,
        sideMat,
      ]);
      body.position.y = bh / 2;
      body.castShadow = true;
      body.receiveShadow = true;
      group.add(body);

      // Rooftop neon trim
      const trim = new THREE.Mesh(
        new THREE.BoxGeometry(bw + 0.18, 0.14, bd + 0.18),
        new THREE.MeshStandardMaterial({
          color: accent,
          emissive: accent,
          emissiveIntensity: b.unlocked ? 0.9 : 0.15,
        }),
      );
      trim.position.y = bh + 0.08;
      group.add(trim);

      // HQ Tier Penthouse Crown (scales visibly as player expands HQ!)
      if (isHq && hqTier >= 2) {
        const crown = new THREE.Mesh(
          new THREE.BoxGeometry(bw * 0.65, 0.7 + hqTier * 0.25, bd * 0.65),
          new THREE.MeshStandardMaterial({
            color: accent,
            emissive: accent,
            emissiveIntensity: 0.45,
            roughness: 0.2,
            metalness: 0.6,
          }),
        );
        crown.position.y = bh + 0.45 + hqTier * 0.12;
        group.add(crown);
      }

      // Mission Marker Beacon floating above building
      const beacon = new THREE.Mesh(
        new THREE.OctahedronGeometry(0.42, 0),
        new THREE.MeshStandardMaterial({
          color: b.unlocked ? accent : '#20d6c9',
          emissive: b.unlocked ? accent : '#20d6c9',
          emissiveIntensity: 1.0,
        }),
      );
      beacon.position.y = bh + (isHq ? 2.1 : 1.3);
      group.add(beacon);
      beacons.push({ mesh: beacon, baseY: beacon.position.y, phase: idx * 0.9 });

      // Glowing Ground Interaction Ring around Building
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(bw * 0.68, bw * 0.78, 32),
        new THREE.MeshBasicMaterial({
          color: b.unlocked ? accent : '#64748b',
          transparent: true,
          opacity: 0.45,
          side: THREE.DoubleSide,
        }),
      );
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = 0.04;
      group.add(ring);
      ringMap.set(b.id, ring);

      scene.add(group);
    });

    // City Park Trees & Streetlamps
    const trunkMat = new THREE.MeshStandardMaterial({ color: '#452c1e' });
    const leafMat = new THREE.MeshStandardMaterial({ color: '#15803d', roughness: 0.85 });
    const treePositions: [number, number][] = [
      [-6.5, 6.5],
      [6.5, 6.5],
      [-6.5, -6.5],
      [6.5, -6.5],
      [-24, 0],
      [24, 0],
      [0, 24],
    ];
    for (const [tx, tz] of treePositions) {
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.18, 1.1, 8), trunkMat);
      trunk.position.set(tx, 0.55, tz);
      const crown = new THREE.Mesh(new THREE.SphereGeometry(0.85, 10, 8), leafMat);
      crown.position.set(tx, 1.55, tz);
      crown.castShadow = true;
      scene.add(trunk, crown);
    }

    // Controllable Third-Person Founder Character
    const founder = createArticulatedMiniatureFigure('founder', { seated: false, scale: 1.25 });
    scene.add(founder.group);

    // Keyboard & Mouse Drag Camera Rotation
    const keys = new Set<string>();
    const onKeyDown = (e: KeyboardEvent) => {
      const k = e.key.toLowerCase();
      if (['arrowup', 'arrowdown', 'arrowleft', 'arrowright', ' '].includes(k)) {
        e.preventDefault();
      }
      if (k === 'escape') {
        onPauseRef.current();
        return;
      }
      if (pausedRef.current) return;
      keys.add(k);
      if (k === ' ') {
        if (controllerRef.current.jump()) soundEngine.play('jump');
      }
      if (k === 'e') {
        const nid = controllerRef.current.player.nearbyBuildingId;
        if (nid) {
          const found = buildingsRef.current.find((b) => b.id === nid);
          if (found) {
            soundEngine.play('interact');
            onInteractRef.current(found);
          }
        }
      }
    };
    const onKeyUp = (e: KeyboardEvent) => keys.delete(e.key.toLowerCase());

    let dragging = false;
    let lastMouseX = 0;
    const onPointerDown = (e: PointerEvent) => {
      dragging = true;
      lastMouseX = e.clientX;
    };
    const onPointerMove = (e: PointerEvent) => {
      if (!dragging || pausedRef.current) return;
      const dx = e.clientX - lastMouseX;
      lastMouseX = e.clientX;
      controllerRef.current.player.cameraYaw -= dx * 0.006;
    };
    const onPointerUp = () => {
      dragging = false;
    };

    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);
    renderer.domElement.addEventListener('pointerdown', onPointerDown);
    window.addEventListener('pointermove', onPointerMove);
    window.addEventListener('pointerup', onPointerUp);

    const clock = new THREE.Clock();
    let hudTimer = 0;
    let rafId = 0;

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const dt = Math.min(0.05, clock.getDelta());
      const elapsed = clock.getElapsedTime();

      if (!pausedRef.current) {
        const forward =
          (keys.has('w') || keys.has('arrowup') ? 1 : 0) -
          (keys.has('s') || keys.has('arrowdown') ? 1 : 0) +
          virtualInputRef.current.forward;
        const right =
          (keys.has('d') || keys.has('arrowright') ? 1 : 0) -
          (keys.has('a') || keys.has('arrowleft') ? 1 : 0) +
          virtualInputRef.current.right;
        const sprint = keys.has('shift') || virtualInputRef.current.sprint;

        const p = controllerRef.current.step(dt, { forward, right, sprint });

        founder.group.position.set(p.x, p.y, p.z);
        founder.group.rotation.y = p.facingYaw;
        founder.setAction(p.isMoving ? 'Walk' : 'Idle');
        founder.update(elapsed * (p.isSprinting ? 2.1 : p.isMoving ? 1.3 : 0.7), dt);

        // Smooth Third-Person Follow Camera
        const camDist = 11.5;
        const camHeight = 6.2;
        const targetCamX = p.x + Math.sin(p.cameraYaw) * camDist;
        const targetCamZ = p.z + Math.cos(p.cameraYaw) * camDist;
        camera.position.x += (targetCamX - camera.position.x) * Math.min(1, dt * 8);
        camera.position.y += (p.y + camHeight - camera.position.y) * Math.min(1, dt * 8);
        camera.position.z += (targetCamZ - camera.position.z) * Math.min(1, dt * 8);
        camera.lookAt(p.x, p.y + 1.5, p.z);

        // Animate beacons & highlight nearby building ring
        for (const rb of beacons) {
          rb.mesh.position.y = rb.baseY + Math.sin(elapsed * 2.4 + rb.phase) * 0.18;
          rb.mesh.rotation.y = elapsed * 1.4;
        }
        ringMap.forEach((ring, id) => {
          const mat = ring.material as THREE.MeshBasicMaterial;
          const active = id === p.nearbyBuildingId;
          mat.opacity = active ? 0.92 : 0.35;
          ring.scale.setScalar(active ? 1.08 + Math.sin(elapsed * 5) * 0.04 : 1);
        });

        hudTimer += dt;
        if (hudTimer >= 0.08) {
          hudTimer = 0;
          onPlayerUpdateRef.current({ ...p });
        }
      }

      renderer.render(scene, camera);
    };
    animate();

    const handleResize = () => {
      if (!container) return;
      const nw = container.clientWidth || 1024;
      const nh = container.clientHeight || 580;
      camera.aspect = nw / nh;
      camera.updateProjectionMatrix();
      renderer.setSize(nw, nh);
    };
    window.addEventListener('resize', handleResize);

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
      renderer.domElement.removeEventListener('pointerdown', onPointerDown);
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('pointerup', onPointerUp);
      window.removeEventListener('resize', handleResize);
      disposeThreeResources(scene, renderer);
    };
  }, [webglOk, buildings, hqTier, hqTheme, dayMode, controllerRef, virtualInputRef]);

  if (!webglOk) {
    return (
      <div className="flex h-full min-h-[480px] items-center justify-center rounded-3xl border border-white/10 bg-[#080E1F] p-8 text-center">
        <p className="text-sm text-[#b7ccd1]">WebGL is required for Full 3D Startup City. Use the 2D Miniature World Directory instead.</p>
      </div>
    );
  }

  return (
    <div
      ref={mountRef}
      className="h-full w-full cursor-grab active:cursor-grabbing"
      aria-label="Full 3D Explorable Startup City"
    />
  );
}
