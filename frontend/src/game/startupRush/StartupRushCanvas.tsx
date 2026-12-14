import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import {
  configureRenderer,
  createWindowGridTexture,
  disposeThreeResources,
  isWebGLAvailable,
} from '../../components/three/core/sceneUtils';
import { createArticulatedMiniatureFigure } from '../../components/three/characters/CharacterSystem';
import { LANE_WIDTH, laneToX, StartupRushEngine } from './engine';
import { RUSH_ENVIRONMENTS } from './catalog';
import type { EnvironmentCode } from '../../api/game';
import type { RushHudSnapshot, RushRunResult, RushTrackEntity } from './types';

interface StartupRushCanvasProps {
  engineRef: React.MutableRefObject<StartupRushEngine>;
  environmentCode: EnvironmentCode;
  graphicsQuality?: 'high' | 'medium' | 'low';
  onHudUpdate: (hud: RushHudSnapshot) => void;
  onRunFinished: (result: RushRunResult) => void;
  onFpsUpdate?: (fps: number) => void;
}

function buildEntityMesh(ent: RushTrackEntity): THREE.Group {
  const group = new THREE.Group();

  if (ent.category === 'collectible') {
    if (ent.kind === 'customer') {
      const orb = new THREE.Mesh(
        new THREE.IcosahedronGeometry(0.42, 0),
        new THREE.MeshStandardMaterial({
          color: '#37d6c0',
          emissive: '#06b6d4',
          emissiveIntensity: 0.75,
          roughness: 0.2,
          metalness: 0.4,
        }),
      );
      orb.position.y = 0.95;
      orb.castShadow = true;
      group.add(orb);
    } else if (ent.kind === 'investor') {
      const gem = new THREE.Mesh(
        new THREE.OctahedronGeometry(0.48, 0),
        new THREE.MeshStandardMaterial({
          color: '#f6c453',
          emissive: '#f59e0b',
          emissiveIntensity: 0.85,
          roughness: 0.15,
          metalness: 0.7,
        }),
      );
      gem.position.y = 1.05;
      gem.castShadow = true;
      group.add(gem);
    } else {
      const ring = new THREE.Mesh(
        new THREE.TorusGeometry(0.42, 0.11, 10, 20),
        new THREE.MeshStandardMaterial({
          color: '#39d9a5',
          emissive: '#10b981',
          emissiveIntensity: 0.9,
          roughness: 0.2,
        }),
      );
      ring.position.y = 1.0;
      group.add(ring);
    }
    return group;
  }

  // Obstacles
  if (ent.kind === 'burn_barrier') {
    // Low hurdle — jump over it
    const postMat = new THREE.MeshStandardMaterial({ color: '#334155', metalness: 0.6, roughness: 0.35 });
    const barMat = new THREE.MeshStandardMaterial({
      color: '#f6b94b',
      emissive: '#ea580c',
      emissiveIntensity: 0.75,
      roughness: 0.3,
    });
    const postL = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.95, 0.18), postMat);
    postL.position.set(-0.85, 0.475, 0);
    const postR = postL.clone();
    postR.position.x = 0.85;
    const beam = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.38, 0.24), barMat);
    beam.position.y = 0.72;
    beam.castShadow = true;
    group.add(postL, postR, beam);
    return group;
  }

  if (ent.kind === 'compliance_gate') {
    // Overhead beam — slide underneath it!
    const pillarMat = new THREE.MeshStandardMaterial({ color: '#475569', metalness: 0.6, roughness: 0.35 });
    const topMat = new THREE.MeshStandardMaterial({
      color: '#a78bfa',
      emissive: '#7c3aed',
      emissiveIntensity: 0.8,
      roughness: 0.25,
    });
    const pillarL = new THREE.Mesh(new THREE.BoxGeometry(0.2, 2.4, 0.24), pillarMat);
    pillarL.position.set(-0.92, 1.2, 0);
    const pillarR = pillarL.clone();
    pillarR.position.x = 0.92;
    const sign = new THREE.Mesh(new THREE.BoxGeometry(2.05, 0.95, 0.34), topMat);
    sign.position.y = 1.62;
    sign.castShadow = true;
    group.add(pillarL, pillarR, sign);
    return group;
  }

  // Full-lane Competitor Wall — switch lanes to dodge
  const wall = new THREE.Mesh(
    new THREE.BoxGeometry(1.88, 2.45, 0.75),
    new THREE.MeshStandardMaterial({
      color: '#ff647c',
      emissive: '#be123c',
      emissiveIntensity: 0.55,
      roughness: 0.35,
      metalness: 0.35,
    }),
  );
  wall.position.y = 1.225;
  wall.castShadow = true;
  group.add(wall);
  return group;
}

export function StartupRushCanvas({
  engineRef,
  environmentCode,
  graphicsQuality = 'high',
  onHudUpdate,
  onRunFinished,
  onFpsUpdate,
}: StartupRushCanvasProps) {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [webglOk, setWebglOk] = useState<boolean>(() => isWebGLAvailable());
  const finishedNotifiedRef = useRef(false);
  const onHudUpdateRef = useRef(onHudUpdate);
  const onRunFinishedRef = useRef(onRunFinished);
  const onFpsUpdateRef = useRef(onFpsUpdate);
  onHudUpdateRef.current = onHudUpdate;
  onRunFinishedRef.current = onRunFinished;
  onFpsUpdateRef.current = onFpsUpdate;

  useEffect(() => {
    if (!webglOk) return;
    const container = mountRef.current;
    if (!container) return;

    const envTheme = RUSH_ENVIRONMENTS[environmentCode];
    const maxDpr = graphicsQuality === 'high' ? 1.75 : graphicsQuality === 'medium' ? 1.25 : 0.9;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = configureRenderer(container, maxDpr);
    } catch {
      setWebglOk(false);
      return;
    }

    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(envTheme.skyColor);
    scene.fog = new THREE.Fog(envTheme.fogColor, 24, 78);

    const width = container.clientWidth || 1024;
    const height = container.clientHeight || 560;
    const camera = new THREE.PerspectiveCamera(54, width / height, 0.1, 110);
    camera.position.set(0, 4.3, 7.6);
    camera.lookAt(0, 1.4, -12);

    // Cyberpunk-clean Startup City Lighting
    scene.add(new THREE.HemisphereLight('#c7d2fe', '#0b1020', 1.15));
    const sun = new THREE.DirectionalLight('#f8fafc', 1.55);
    sun.position.set(8, 16, 10);
    sun.castShadow = true;
    scene.add(sun);

    const cyanFill = new THREE.PointLight('#37d6c0', 2.2, 26);
    cyanFill.position.set(-5, 4, -8);
    scene.add(cyanFill);

    const violetFill = new THREE.PointLight('#8b7cff', 2.0, 26);
    violetFill.position.set(5, 4, -18);
    scene.add(violetFill);

    // 3-Lane District Avenue Road
    const roadWidth = LANE_WIDTH * 3 + 1.4;
    const road = new THREE.Mesh(
      new THREE.PlaneGeometry(roadWidth, 120),
      new THREE.MeshStandardMaterial({ color: envTheme.roadColor, roughness: 0.75, metalness: 0.15 }),
    );
    road.rotation.x = -Math.PI / 2;
    road.position.set(0, 0, -45);
    road.receiveShadow = true;
    scene.add(road);

    // Glowing Lane Dividers & Curbs
    const lineMat = new THREE.MeshBasicMaterial({ color: envTheme.laneLineColor, transparent: true, opacity: 0.5 });
    const curbMat = new THREE.MeshStandardMaterial({
      color: '#1e293b',
      emissive: envTheme.curbEmissive,
      emissiveIntensity: 0.4,
    });
    for (const x of [-LANE_WIDTH / 2, LANE_WIDTH / 2]) {
      const divider = new THREE.Mesh(new THREE.PlaneGeometry(0.08, 120), lineMat);
      divider.rotation.x = -Math.PI / 2;
      divider.position.set(x, 0.015, -45);
      scene.add(divider);
    }
    for (const side of [-1, 1]) {
      const curb = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.24, 120), curbMat);
      curb.position.set(side * (roadWidth / 2 + 0.2), 0.12, -45);
      scene.add(curb);
    }

    // Scrolling Speed Markers on Road
    const dashStrips: THREE.Mesh[] = [];
    const dashMat = new THREE.MeshBasicMaterial({ color: '#38bdf8', transparent: true, opacity: 0.28 });
    for (let i = 0; i < 14; i += 1) {
      const strip = new THREE.Mesh(new THREE.PlaneGeometry(roadWidth - 0.6, 0.18), dashMat);
      strip.rotation.x = -Math.PI / 2;
      strip.position.set(0, 0.01, -i * 6);
      scene.add(strip);
      dashStrips.push(strip);
    }

    // Scrolling Architectural Glass Skyscrapers + District Props Lining Both Sides
    const winTexA = createWindowGridTexture({
      rows: 8,
      cols: 4,
      litWarm: envTheme.buildingWarmLight,
      litCool: envTheme.buildingCoolLight,
      seed: 11 + environmentCode.length,
    });
    const winTexB = createWindowGridTexture({
      rows: 6,
      cols: 4,
      litWarm: envTheme.buildingWarmLight,
      litCool: envTheme.curbEmissive,
      seed: 37 + environmentCode.length,
    });
    const bldMatA = new THREE.MeshStandardMaterial({
      color: '#cbd5e1',
      map: winTexA ?? undefined,
      emissive: envTheme.buildingCoolLight,
      emissiveMap: winTexA ?? undefined,
      emissiveIntensity: 0.36,
      roughness: 0.35,
      metalness: 0.45,
    });
    const bldMatB = new THREE.MeshStandardMaterial({
      color: '#cbd5e1',
      map: winTexB ?? undefined,
      emissive: envTheme.curbEmissive,
      emissiveMap: winTexB ?? undefined,
      emissiveIntensity: 0.34,
      roughness: 0.35,
      metalness: 0.45,
    });

    const sceneryBuildings: THREE.Group[] = [];
    const propMat = new THREE.MeshStandardMaterial({
      color: envTheme.propType === 'trees' ? '#15803d' : envTheme.laneLineColor,
      emissive: envTheme.propType === 'trees' ? '#052e16' : envTheme.curbEmissive,
      emissiveIntensity: 0.35,
      roughness: 0.5,
    });
    for (let i = 0; i < 16; i += 1) {
      const side = i % 2 === 0 ? -1 : 1;
      const bh = 6 + ((i * 3) % 9);
      const bw = 3.2 + (i % 3) * 0.8;
      const bd = 4.5;
      const group = new THREE.Group();
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, bd), i % 3 === 0 ? bldMatA : bldMatB);
      mesh.position.y = bh / 2;
      group.add(mesh);

      // Distinct per-environment roadside prop (trees, awnings, server racks, pillars, monuments)
      const prop = new THREE.Mesh(
        envTheme.propType === 'trees'
          ? new THREE.SphereGeometry(0.62, 10, 8)
          : envTheme.propType === 'awnings'
            ? new THREE.BoxGeometry(1.1, 0.25, 2.2)
            : new THREE.BoxGeometry(0.55, 1.9, 0.55),
        propMat,
      );
      prop.position.set(-side * (bw / 2 + 0.75), envTheme.propType === 'awnings' ? 1.8 : 1.0, 0);
      group.add(prop);

      group.position.set(side * (roadWidth / 2 + 2.8 + (i % 2) * 0.6), 0, -i * 5.2);
      scene.add(group);
      sceneryBuildings.push(group);
    }

    // Controllable 3D Founder Character (reusing CharacterSystem!)
    const founder = createArticulatedMiniatureFigure('founder', { seated: false, scale: 1.25 });
    founder.group.rotation.y = Math.PI; // Face forward down the -Z avenue
    founder.setAction('Walk');
    scene.add(founder.group);

    // Emerald Shield Aura around Founder
    const shieldSphere = new THREE.Mesh(
      new THREE.SphereGeometry(1.05, 16, 14),
      new THREE.MeshBasicMaterial({
        color: '#39d9a5',
        transparent: true,
        opacity: 0.22,
        wireframe: true,
      }),
    );
    shieldSphere.position.y = 0.95;
    shieldSphere.visible = false;
    founder.group.add(shieldSphere);

    // Track entity mesh pool keyed by entity ID
    const entityMeshes = new Map<number, THREE.Group>();

    // Keyboard controls
    const onKeyDown = (e: KeyboardEvent) => {
      const engine = engineRef.current;
      const key = e.key.toLowerCase();
      if (['arrowleft', 'arrowright', 'arrowup', 'arrowdown', ' '].includes(key)) {
        e.preventDefault();
      }
      if (key === 'a' || key === 'arrowleft') engine.moveLeft();
      else if (key === 'd' || key === 'arrowright') engine.moveRight();
      else if (key === 'w' || key === 'arrowup' || key === ' ') {
        if (engine.state.phase === 'ready') engine.start();
        else engine.jump();
      } else if (key === 's' || key === 'arrowdown') engine.slide();
      else if (key === 'p' || key === 'escape') engine.togglePause();
    };
    window.addEventListener('keydown', onKeyDown);

    // Touch swipe controls on canvas
    let touchStartX = 0;
    let touchStartY = 0;
    const onTouchStart = (e: TouchEvent) => {
      const t = e.touches[0];
      if (!t) return;
      touchStartX = t.clientX;
      touchStartY = t.clientY;
    };
    const onTouchEnd = (e: TouchEvent) => {
      const t = e.changedTouches[0];
      if (!t) return;
      const dx = t.clientX - touchStartX;
      const dy = t.clientY - touchStartY;
      const engine = engineRef.current;
      if (Math.abs(dx) > Math.abs(dy) && Math.abs(dx) > 28) {
        if (dx < 0) engine.moveLeft();
        else engine.moveRight();
      } else if (Math.abs(dy) > 28) {
        if (dy < 0) engine.jump();
        else engine.slide();
      }
    };
    renderer.domElement.addEventListener('touchstart', onTouchStart, { passive: true });
    renderer.domElement.addEventListener('touchend', onTouchEnd, { passive: true });

    const clock = new THREE.Clock();
    let hudTimer = 0;
    let fpsFrames = 0;
    let fpsElapsed = 0;
    let rafId = 0;

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const dt = Math.min(0.05, clock.getDelta());
      const elapsed = clock.getElapsedTime();
      fpsFrames += 1;
      fpsElapsed += dt;
      if (fpsElapsed >= 0.75) {
        onFpsUpdateRef.current?.(Math.round(fpsFrames / fpsElapsed));
        fpsFrames = 0;
        fpsElapsed = 0;
      }
      const engine = engineRef.current;
      const s = engine.state;

      if (s.phase === 'playing') {
        finishedNotifiedRef.current = false;
        engine.step(dt);

        // Scroll avenue markers & skyline buildings
        for (const strip of dashStrips) {
          strip.position.z += s.speedMps * dt;
          if (strip.position.z > 8) strip.position.z -= 84;
        }
        for (const b of sceneryBuildings) {
          b.position.z += s.speedMps * dt;
          if (b.position.z > 10) b.position.z -= 83.2;
        }
      }

      // Update Founder character transform, slide/landing squash & invulnerability blink
      founder.group.position.set(s.playerX, s.playerY, 0);
      const isSliding = s.slideTimer > 0 && s.playerY < 0.2;
      const landingSquash = s.landingTimer > 0 ? 0.86 : 1.0;
      founder.group.scale.set(
        1.25 * (s.landingTimer > 0 ? 1.12 : 1.0),
        (isSliding ? 0.62 : 1.25) * landingSquash,
        1.25,
      );
      founder.group.visible = s.invulnerableTimer <= 0 || Math.floor(elapsed * 16) % 2 === 0;
      const targetTilt = (laneToX(s.lane) - s.playerX) * -0.14;
      founder.group.rotation.z = targetTilt;
      founder.setAction(s.phase === 'playing' ? 'Walk' : 'Idle');
      founder.update(elapsed * (s.phase === 'playing' ? 1.8 : 0.7), dt);

      shieldSphere.visible = s.hasShield;
      if (s.hasShield) shieldSphere.rotation.y = elapsed * 2.2;

      // Sync active track entity meshes
      const aliveIds = new Set<number>();
      for (const ent of s.entities) {
        if (ent.collectedOrHit) continue;
        aliveIds.add(ent.id);
        let mesh = entityMeshes.get(ent.id);
        if (!mesh) {
          mesh = buildEntityMesh(ent);
          scene.add(mesh);
          entityMeshes.set(ent.id, mesh);
        }
        mesh.position.set(laneToX(ent.lane), 0, ent.z);
        if (ent.category === 'collectible') {
          mesh.rotation.y = elapsed * 2.8;
          mesh.position.y = Math.sin(elapsed * 4 + ent.id) * 0.14;
        }
      }
      for (const [id, mesh] of entityMeshes.entries()) {
        if (!aliveIds.has(id)) {
          scene.remove(mesh);
          entityMeshes.delete(id);
        }
      }

      // Dynamic camera follow + subtle shake on impact
      const shakeX = s.shakeTimer > 0 ? Math.sin(elapsed * 55) * 0.24 : 0;
      const shakeY = s.shakeTimer > 0 ? Math.cos(elapsed * 48) * 0.16 : 0;
      camera.position.x += (s.playerX * 0.42 + shakeX - camera.position.x) * Math.min(1, dt * 8);
      camera.position.y = 4.3 + s.playerY * 0.28 + shakeY;
      camera.lookAt(s.playerX * 0.35, 1.35, -14);

      renderer.render(scene, camera);

      // Throttle React HUD snapshots to ~16 Hz
      hudTimer += dt;
      if (hudTimer >= 0.06) {
        hudTimer = 0;
        onHudUpdateRef.current(engine.getHudSnapshot());
      }

      if (s.phase === 'finished' && !finishedNotifiedRef.current) {
        finishedNotifiedRef.current = true;
        onHudUpdateRef.current(engine.getHudSnapshot());
        onRunFinishedRef.current(engine.buildResult());
      }
    };

    onHudUpdateRef.current(engineRef.current.getHudSnapshot());
    animate();

    const handleResize = () => {
      if (!container) return;
      const nw = container.clientWidth || 1024;
      const nh = container.clientHeight || 560;
      camera.aspect = nw / nh;
      camera.updateProjectionMatrix();
      renderer.setSize(nw, nh);
    };
    window.addEventListener('resize', handleResize);

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('resize', handleResize);
      renderer.domElement.removeEventListener('touchstart', onTouchStart);
      renderer.domElement.removeEventListener('touchend', onTouchEnd);
      disposeThreeResources(scene, renderer);
    };
  }, [webglOk, engineRef, environmentCode, graphicsQuality]);

  if (!webglOk) {
    return (
      <div className="flex h-full min-h-[480px] items-center justify-center rounded-3xl border border-white/10 bg-[#070D1F] p-8 text-center">
        <div className="max-w-md space-y-2">
          <h2 className="text-lg font-bold text-[#F5F7FF]">WebGL Required for 3D Startup Rush</h2>
          <p className="text-xs text-[#9BA9C2]">
            Enable hardware acceleration / WebGL in Microsoft Edge to play the 3D endless-runner mode.
          </p>
        </div>
      </div>
    );
  }

  return <div ref={mountRef} className="h-full w-full" aria-label="Startup Rush 3D Game Canvas" />;
}
