import * as THREE from 'three';

function makeCanvasTexture(
  width: number,
  height: number,
  draw: (ctx: CanvasRenderingContext2D, w: number, h: number) => void,
  repeatX = 1,
  repeatY = 1,
): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  if (ctx) draw(ctx, width, height);
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export interface ArchitecturalMaterialPack {
  woodFloor: THREE.MeshStandardMaterial;
  marbleCorridor: THREE.MeshStandardMaterial;
  carpetOffice: THREE.MeshStandardMaterial;
  plasterWall: THREE.MeshStandardMaterial;
  woodSlatWall: THREE.MeshStandardMaterial;
  walnutWood: THREE.MeshStandardMaterial;
  oakWood: THREE.MeshStandardMaterial;
  brushedMetal: THREE.MeshStandardMaterial;
  glassPartition: THREE.MeshPhysicalMaterial;
  leatherDark: THREE.MeshStandardMaterial;
  fabricWarm: THREE.MeshStandardMaterial;
  ceilingTile: THREE.MeshStandardMaterial;
  dispose: () => void;
}

export function createArchitecturalMaterials(dayMode: boolean): ArchitecturalMaterialPack {
  const textures: THREE.Texture[] = [];

  const woodTex = makeCanvasTexture(
    256,
    256,
    (ctx, w, h) => {
      ctx.fillStyle = dayMode ? '#b9895b' : '#7b5839';
      ctx.fillRect(0, 0, w, h);
      for (let y = 0; y < h; y += 32) {
        ctx.fillStyle = y % 64 === 0 ? 'rgba(0,0,0,0.06)' : 'rgba(255,255,255,0.04)';
        ctx.fillRect(0, y, w, 30);
        ctx.strokeStyle = 'rgba(55,30,10,0.22)';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }
      for (let i = 0; i < 60; i++) {
        ctx.strokeStyle = 'rgba(65,35,15,0.08)';
        ctx.beginPath();
        const yy = (i * 19) % h;
        ctx.moveTo(0, yy);
        ctx.lineTo(w, yy + 3);
        ctx.stroke();
      }
    },
    6,
    6,
  );
  textures.push(woodTex);

  const marbleTex = makeCanvasTexture(
    256,
    256,
    (ctx, w, h) => {
      ctx.fillStyle = dayMode ? '#e8e4dc' : '#333b48';
      ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = dayMode ? 'rgba(148,140,128,0.28)' : 'rgba(15,23,42,0.4)';
      ctx.lineWidth = 2;
      for (let i = 0; i <= w; i += 64) {
        ctx.beginPath();
        ctx.moveTo(i, 0);
        ctx.lineTo(i, h);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(0, i);
        ctx.lineTo(w, i);
        ctx.stroke();
      }
    },
    10,
    4,
  );
  textures.push(marbleTex);

  const carpetTex = makeCanvasTexture(
    128,
    128,
    (ctx, w, h) => {
      ctx.fillStyle = dayMode ? '#cfd6de' : '#263042';
      ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = dayMode ? 'rgba(100,116,139,0.12)' : 'rgba(255,255,255,0.04)';
      for (let x = 0; x < w; x += 8) {
        for (let y = 0; y < h; y += 8) {
          if ((x + y) % 16 === 0) ctx.fillRect(x, y, 4, 4);
        }
      }
    },
    8,
    8,
  );
  textures.push(carpetTex);

  const slatTex = makeCanvasTexture(
    256,
    256,
    (ctx, w, h) => {
      ctx.fillStyle = '#2b211a';
      ctx.fillRect(0, 0, w, h);
      for (let x = 0; x < w; x += 16) {
        ctx.fillStyle = dayMode ? '#9c6b43' : '#6e4a2e';
        ctx.fillRect(x + 2, 0, 11, h);
      }
    },
    3,
    1,
  );
  textures.push(slatTex);

  const materials: THREE.Material[] = [];
  const reg = <T extends THREE.Material>(m: T): T => {
    materials.push(m);
    return m;
  };

  return {
    woodFloor: reg(new THREE.MeshStandardMaterial({ map: woodTex, roughness: 0.48, metalness: 0.05 })),
    marbleCorridor: reg(new THREE.MeshStandardMaterial({ map: marbleTex, roughness: 0.28, metalness: 0.1 })),
    carpetOffice: reg(new THREE.MeshStandardMaterial({ map: carpetTex, roughness: 0.88, metalness: 0.0 })),
    plasterWall: reg(
      new THREE.MeshStandardMaterial({
        color: dayMode ? 0xf3f1ec : 0x262e3d,
        roughness: 0.85,
        metalness: 0.02,
      }),
    ),
    woodSlatWall: reg(new THREE.MeshStandardMaterial({ map: slatTex, roughness: 0.55 })),
    walnutWood: reg(new THREE.MeshStandardMaterial({ color: dayMode ? 0x6b4426 : 0x4d301b, roughness: 0.38, metalness: 0.08 })),
    oakWood: reg(new THREE.MeshStandardMaterial({ color: dayMode ? 0xc89d6c : 0x8f6b43, roughness: 0.45, metalness: 0.04 })),
    brushedMetal: reg(new THREE.MeshStandardMaterial({ color: dayMode ? 0x64748b : 0x475569, roughness: 0.3, metalness: 0.75 })),
    glassPartition: reg(
      new THREE.MeshPhysicalMaterial({
        color: dayMode ? 0xdbeafe : 0x93c5fd,
        transparent: true,
        opacity: dayMode ? 0.24 : 0.2,
        roughness: 0.08,
        metalness: 0.05,
        reflectivity: 0.85,
      }),
    ),
    leatherDark: reg(new THREE.MeshStandardMaterial({ color: 0x1f242d, roughness: 0.42, metalness: 0.12 })),
    fabricWarm: reg(new THREE.MeshStandardMaterial({ color: dayMode ? 0x94a3b8 : 0x475569, roughness: 0.88 })),
    ceilingTile: reg(
      new THREE.MeshStandardMaterial({
        color: dayMode ? 0xf8fafc : 0x1e2533,
        roughness: 0.9,
      }),
    ),
    dispose: () => {
      materials.forEach((m) => m.dispose());
      textures.forEach((t) => t.dispose());
    },
  };
}
