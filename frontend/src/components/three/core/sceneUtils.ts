import * as THREE from 'three';

export type LightingPreset = 'night' | 'twilight' | 'boardroom' | 'interior';

let cachedWebGLAvailability: boolean | null = null;

export function isWebGLAvailable(): boolean {
  if (typeof window === 'undefined') return false;
  if (cachedWebGLAvailability !== null) return cachedWebGLAvailability;
  try {
    const canvas = document.createElement('canvas');
    const gl =
      window.WebGLRenderingContext &&
      (canvas.getContext('webgl2') || canvas.getContext('webgl'));
    if (gl) {
      // Immediately release the probe context so it never consumes one of the browser's WebGL slots
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      cachedWebGLAvailability = true;
      return true;
    }
    cachedWebGLAvailability = false;
    return false;
  } catch {
    cachedWebGLAvailability = false;
    return false;
  }
}

export function disposeThreeResources(
  scene: THREE.Scene,
  renderer: THREE.WebGLRenderer,
): void {
  scene.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (mesh.geometry) {
      mesh.geometry.dispose();
    }
    if (mesh.material) {
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      for (const mat of mats) {
        const std = mat as THREE.MeshStandardMaterial;
        if (std.map) std.map.dispose();
        if (std.emissiveMap) std.emissiveMap.dispose();
        if (std.roughnessMap) std.roughnessMap.dispose();
        if (std.normalMap) std.normalMap.dispose();
        mat.dispose();
      }
    }
  });
  renderer.dispose();
  try {
    renderer.forceContextLoss();
  } catch {
    // Some headless or already-lost contexts ignore forceContextLoss
  }
  if (renderer.domElement.parentNode) {
    renderer.domElement.parentNode.removeChild(renderer.domElement);
  }
}

export function configureRenderer(
  container: HTMLElement,
  maxPixelRatio = 2,
): THREE.WebGLRenderer {
  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: true,
    powerPreference: 'high-performance',
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, maxPixelRatio));
  renderer.setSize(container.clientWidth || 640, container.clientHeight || 360);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  return renderer;
}

export function applyArchitecturalLighting(
  scene: THREE.Scene,
  preset: LightingPreset,
): void {
  if (preset === 'night') {
    const hemi = new THREE.HemisphereLight('#7aa2f7', '#071c20', 0.85);
    scene.add(hemi);

    const moon = new THREE.DirectionalLight('#c7d9ff', 1.35);
    moon.position.set(12, 18, 10);
    moon.castShadow = true;
    moon.shadow.mapSize.width = 1024;
    moon.shadow.mapSize.height = 1024;
    moon.shadow.camera.near = 1;
    moon.shadow.camera.far = 45;
    moon.shadow.camera.left = -12;
    moon.shadow.camera.right = 12;
    moon.shadow.camera.top = 12;
    moon.shadow.camera.bottom = -12;
    scene.add(moon);

    const warmLobby = new THREE.PointLight('#fbbf24', 2.4, 16);
    warmLobby.position.set(0, 1.8, 3.2);
    scene.add(warmLobby);

    const cyanRim = new THREE.PointLight('#38e8da', 1.6, 20);
    cyanRim.position.set(-7, 5, -6);
    scene.add(cyanRim);
    return;
  }

  if (preset === 'boardroom') {
    const hemi = new THREE.HemisphereLight('#f1f5f9', '#1e293b', 1.35);
    scene.add(hemi);

    const overhead = new THREE.DirectionalLight('#fff7ed', 1.75);
    overhead.position.set(4, 10, 5);
    overhead.castShadow = true;
    overhead.shadow.mapSize.width = 1024;
    overhead.shadow.mapSize.height = 1024;
    scene.add(overhead);

    const tableWarm = new THREE.PointLight('#fde68a', 2.4, 14);
    tableWarm.position.set(0, 3.2, 0.5);
    scene.add(tableWarm);

    const screenGlow = new THREE.PointLight('#38e8da', 1.5, 12);
    screenGlow.position.set(0, 2.2, -3.2);
    scene.add(screenGlow);
    return;
  }

  if (preset === 'interior') {
    const hemi = new THREE.HemisphereLight('#e2e8f0', '#1e293b', 1.4);
    scene.add(hemi);

    const key = new THREE.DirectionalLight('#fffbeb', 1.7);
    key.position.set(6, 11, 7);
    key.castShadow = true;
    key.shadow.mapSize.width = 1024;
    key.shadow.mapSize.height = 1024;
    scene.add(key);

    const warmCeiling = new THREE.PointLight('#fef3c7', 1.9, 14);
    warmCeiling.position.set(0, 3.0, 0.8);
    scene.add(warmCeiling);

    const accent = new THREE.PointLight('#38e8da', 1.4, 14);
    accent.position.set(-3.5, 2.8, -2.5);
    scene.add(accent);
    return;
  }

  // twilight architectural campus default
  const hemi = new THREE.HemisphereLight('#cbd5ff', '#0b132b', 0.95);
  scene.add(hemi);

  const key = new THREE.DirectionalLight('#f8fafc', 1.55);
  key.position.set(14, 22, 12);
  key.castShadow = true;
  key.shadow.mapSize.width = 1024;
  key.shadow.mapSize.height = 1024;
  key.shadow.camera.near = 2;
  key.shadow.camera.far = 55;
  key.shadow.camera.left = -16;
  key.shadow.camera.right = 16;
  key.shadow.camera.top = 16;
  key.shadow.camera.bottom = -16;
  scene.add(key);

  const warmFill = new THREE.PointLight('#fbbf24', 1.4, 26);
  warmFill.position.set(8, 5, 8);
  scene.add(warmFill);

  const emeraldFill = new THREE.PointLight('#10b981', 1.3, 28);
  emeraldFill.position.set(-9, 6, -7);
  scene.add(emeraldFill);
}

/**
 * Generates an illuminated architectural facade texture with glowing office interiors.
 */
export function createWindowGridTexture(options?: {
  rows?: number;
  cols?: number;
  frameColor?: string;
  litWarm?: string;
  litCool?: string;
  darkGlass?: string;
  litProbability?: number;
  seed?: number;
}): THREE.CanvasTexture | null {
  if (typeof document === 'undefined') return null;
  const rows = options?.rows ?? 6;
  const cols = options?.cols ?? 4;
  const frameColor = options?.frameColor ?? '#111a2e';
  const litWarm = options?.litWarm ?? '#fde68a';
  const litCool = options?.litCool ?? '#67e8f9';
  const darkGlass = options?.darkGlass ?? '#172542';
  const litProbability = options?.litProbability ?? 0.68;
  let seed = options?.seed ?? 42;

  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;

  ctx.fillStyle = frameColor;
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  const padX = 10;
  const padY = 10;
  const cellW = (canvas.width - padX * (cols + 1)) / cols;
  const cellH = (canvas.height - padY * (rows + 1)) / rows;

  const nextRand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };

  for (let r = 0; r < rows; r += 1) {
    for (let c = 0; c < cols; c += 1) {
      const x = padX + c * (cellW + padX);
      const y = padY + r * (cellH + padY);
      const roll = nextRand();

      if (roll < litProbability) {
        const grad = ctx.createLinearGradient(x, y, x, y + cellH);
        const warm = nextRand() > 0.35;
        grad.addColorStop(0, warm ? '#fef3c7' : '#a5f3fc');
        grad.addColorStop(1, warm ? litWarm : litCool);
        ctx.fillStyle = grad;
        ctx.fillRect(x, y, cellW, cellH);

        // Subtle interior desk / monitor silhouette
        ctx.fillStyle = 'rgba(15, 23, 42, 0.38)';
        ctx.fillRect(x + cellW * 0.14, y + cellH * 0.65, cellW * 0.72, cellH * 0.25);
      } else {
        ctx.fillStyle = darkGlass;
        ctx.fillRect(x, y, cellW, cellH);
      }
    }
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.needsUpdate = true;
  return texture;
}

/**
 * Generates a crisp glowing presentation/monitor screen texture for boardrooms and offices.
 */
export function createMonitorTexture(
  heading: string,
  metrics: string[],
  accentColor = '#38e8da',
): THREE.CanvasTexture | null {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;

  ctx.fillStyle = '#091124';
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  // Subtle grid
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.12)';
  ctx.lineWidth = 1;
  for (let x = 0; x < 512; x += 32) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, 256);
    ctx.stroke();
  }
  for (let y = 0; y < 256; y += 32) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(512, y);
    ctx.stroke();
  }

  // Header accent bar
  ctx.fillStyle = accentColor;
  ctx.fillRect(20, 18, 8, 30);

  ctx.fillStyle = '#f3fafc';
  ctx.font = 'bold 22px Inter, system-ui, sans-serif';
  ctx.fillText(heading.slice(0, 34), 38, 40);

  // Mini chart bars
  const barHeights = [46, 68, 54, 86, 74, 102, 94];
  barHeights.forEach((h, i) => {
    ctx.fillStyle = i === barHeights.length - 1 ? accentColor : 'rgba(55, 214, 192, 0.42)';
    ctx.fillRect(300 + i * 26, 220 - h, 16, h);
  });

  // Metric lines
  ctx.font = '600 17px Inter, system-ui, sans-serif';
  metrics.slice(0, 4).forEach((line, idx) => {
    ctx.fillStyle = idx === 0 ? accentColor : '#cbd5e1';
    ctx.fillText(line.slice(0, 28), 26, 92 + idx * 34);
  });

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/**
 * Generates an architectural campus base plaza texture with roads and sidewalks.
 */
export function createCampusGroundTexture(): THREE.CanvasTexture | null {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;

  // Deep architectural slate plaza
  ctx.fillStyle = '#0f172a';
  ctx.fillRect(0, 0, 512, 512);

  // Paving grid
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.1)';
  ctx.lineWidth = 1;
  for (let i = 0; i <= 512; i += 32) {
    ctx.beginPath();
    ctx.moveTo(i, 0);
    ctx.lineTo(i, 512);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(0, i);
    ctx.lineTo(512, i);
    ctx.stroke();
  }

  // Perimeter avenue
  ctx.strokeStyle = '#1e293b';
  ctx.lineWidth = 34;
  ctx.strokeRect(36, 36, 440, 440);

  // Subtle dashed lane markings
  ctx.setLineDash([12, 12]);
  ctx.strokeStyle = 'rgba(55, 214, 192, 0.35)';
  ctx.lineWidth = 2;
  ctx.strokeRect(36, 36, 440, 440);
  ctx.setLineDash([]);

  // Central courtyard pathways
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.22)';
  ctx.lineWidth = 12;
  ctx.beginPath();
  ctx.moveTo(256, 54);
  ctx.lineTo(256, 458);
  ctx.moveTo(54, 256);
  ctx.lineTo(458, 256);
  ctx.stroke();

  // Central emerald plaza ring
  ctx.strokeStyle = 'rgba(16, 185, 129, 0.32)';
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.arc(256, 256, 68, 0, Math.PI * 2);
  ctx.stroke();

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}
