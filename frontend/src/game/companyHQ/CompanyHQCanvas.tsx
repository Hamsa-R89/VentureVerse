import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import type { CompanyEmployee, RoomActivityStatus } from '../../api/company';
import { isWebGLAvailable } from '../../components/three/core/sceneUtils';
import { soundEngine } from '../audio/soundEngine';
import { createArchitecturalMaterials, type ArchitecturalMaterialPack } from './architecturalMaterials';
import {
  CompanyHQController,
  DOOR_HALF_WIDTH,
  HQ_ROOMS,
  getEmployeeRoomAndPos,
  type HQFloorIndex,
  type HQPlayerState,
  type HQRoomZone,
} from './hqEngine';

export interface HQCanvasTelemetry {
  fps: number;
  drawCalls: number;
  triangles: number;
}

interface CompanyHQCanvasProps {
  controllerRef: React.MutableRefObject<CompanyHQController>;
  activeFloor: HQFloorIndex;
  employees: CompanyEmployee[];
  roomActivity: Record<string, RoomActivityStatus>;
  dayMode: boolean;
  paused: boolean;
  onPlayerUpdate: (p: HQPlayerState) => void;
  onInteractEmployee: (employeeId: string) => void;
  onToggleSit: (seated: boolean, roomId: string) => void;
  onTogglePause: () => void;
  onTelemetry?: (t: HQCanvasTelemetry) => void;
}

function makeRoomSignTexture(title: string, dept: string, accent: string): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 112;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.fillStyle = '#1e293b';
    ctx.fillRect(0, 0, 512, 112);
    ctx.fillStyle = accent;
    ctx.fillRect(0, 0, 14, 112);
    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 30px Segoe UI, sans-serif';
    ctx.fillText(title.toUpperCase().slice(0, 28), 28, 52);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '600 20px Segoe UI, sans-serif';
    ctx.fillText(dept.toUpperCase(), 28, 86);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function addPottedPlant(parent: THREE.Group, x: number, z: number) {
  const pot = new THREE.Mesh(
    new THREE.CylinderGeometry(0.24, 0.18, 0.42, 10),
    new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.6 }),
  );
  pot.position.set(x, 0.21, z);
  pot.castShadow = true;
  parent.add(pot);

  const foliage = new THREE.Mesh(
    new THREE.DodecahedronGeometry(0.42, 1),
    new THREE.MeshStandardMaterial({ color: 0x2d6a4f, roughness: 0.78 }),
  );
  foliage.position.set(x, 0.76, z);
  foliage.castShadow = true;
  parent.add(foliage);
}

function addExecutiveWorkstation(
  parent: THREE.Group,
  x: number,
  z: number,
  facingNorth: boolean,
  mats: ArchitecturalMaterialPack,
  screenAccent: number,
) {
  const desk = new THREE.Mesh(new THREE.BoxGeometry(2.05, 0.08, 0.96), mats.walnutWood);
  desk.position.set(x, 0.74, z);
  desk.castShadow = true;
  desk.receiveShadow = true;
  parent.add(desk);

  const legL = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.72, 0.84), mats.brushedMetal);
  legL.position.set(x - 0.9, 0.36, z);
  parent.add(legL);
  const legR = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.72, 0.84), mats.brushedMetal);
  legR.position.set(x + 0.9, 0.36, z);
  parent.add(legR);

  const dir = facingNorth ? -1 : 1;
  // Dual sleek monitors
  [-0.36, 0.36].forEach((ox) => {
    const mon = new THREE.Mesh(
      new THREE.BoxGeometry(0.62, 0.38, 0.04),
      new THREE.MeshStandardMaterial({
        color: 0x0f172a,
        emissive: screenAccent,
        emissiveIntensity: 0.38,
        roughness: 0.2,
      }),
    );
    mon.position.set(x + ox, 1.04, z + dir * 0.2);
    parent.add(mon);
  });

  // High-back leather ergonomic chair
  const seat = new THREE.Mesh(new THREE.BoxGeometry(0.58, 0.1, 0.56), mats.leatherDark);
  seat.position.set(x, 0.48, z - dir * 1.05);
  parent.add(seat);
  const back = new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.72, 0.1), mats.leatherDark);
  back.position.set(x, 0.84, z - dir * 1.3);
  parent.add(back);
}

function addBookshelf(parent: THREE.Group, x: number, z: number, mats: ArchitecturalMaterialPack) {
  const frame = new THREE.Mesh(new THREE.BoxGeometry(2.0, 2.2, 0.42), mats.walnutWood);
  frame.position.set(x, 1.1, z);
  frame.castShadow = true;
  parent.add(frame);

  const bookColors = [0x1d4ed8, 0xb91c1c, 0x047857, 0xd97706, 0x475569];
  for (let row = 0; row < 3; row++) {
    for (let b = 0; b < 5; b++) {
      const book = new THREE.Mesh(
        new THREE.BoxGeometry(0.28, 0.32, 0.26),
        new THREE.MeshStandardMaterial({ color: bookColors[(row + b) % bookColors.length], roughness: 0.7 }),
      );
      book.position.set(x - 0.68 + b * 0.34, 0.45 + row * 0.62, z + 0.08);
      parent.add(book);
    }
  }
}

function furnishRoom(
  scene: THREE.Scene,
  room: HQRoomZone,
  mats: ArchitecturalMaterialPack,
  roomActivity: Record<string, RoomActivityStatus>,
  alertMeshes: THREE.Mesh[],
) {
  const g = new THREE.Group();
  const [cx, cz] = room.center;
  const [rw, rd] = room.size;
  const accentHex = new THREE.Color(room.accent).getHex();
  const isNorth = room.side === 'north';
  const backZ = isNorth ? cz - rd / 2 + 0.35 : cz + rd / 2 - 0.35;
  const dirToCenter = isNorth ? 1 : -1;

  // Main workstation
  addExecutiveWorkstation(g, room.workstationPos[0], room.workstationPos[1], isNorth, mats, accentHex);

  // Potted indoor plants in corners
  addPottedPlant(g, cx - rw / 2 + 0.85, backZ + dirToCenter * 0.65);
  addPottedPlant(g, cx + rw / 2 - 0.85, backZ + dirToCenter * 0.65);

  // Room-specific realistic architectural interiors
  if (room.id === 'hq') {
    // Private CEO Office: Wood-slat feature wall, bookshelves, 2 visitor armchairs + coffee table, KPI display
    const slat = new THREE.Mesh(new THREE.BoxGeometry(rw - 1.2, 3.1, 0.12), mats.woodSlatWall);
    slat.position.set(cx, 1.55, backZ - 0.15);
    g.add(slat);

    addBookshelf(g, cx - 3.6, backZ + 0.3, mats);
    addBookshelf(g, cx + 3.6, backZ + 0.3, mats);

    // Visitor seating area
    const coffeeTable = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.42, 0.85), mats.oakWood);
    coffeeTable.position.set(cx + 2.8, 0.21, cz + 1.4);
    g.add(coffeeTable);
    [-0.95, 0.95].forEach((ox) => {
      const chair = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.68, 0.72), mats.fabricWarm);
      chair.position.set(cx + 2.8 + ox, 0.34, cz + 1.4);
      g.add(chair);
    });
  } else if (room.id === 'boardroom' || room.id === 'investor_room') {
    // Executive Boardroom: Boat-shaped walnut conference table + 8 leather chairs + large 4K presentation screen
    const table = new THREE.Mesh(new THREE.CylinderGeometry(2.3, 2.3, 0.1, 24), mats.walnutWood);
    table.scale.set(1.55, 1, 0.68);
    table.position.set(cx, 0.76, cz + dirToCenter * 0.4);
    table.castShadow = true;
    g.add(table);

    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      const ch = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.78, 0.55), mats.leatherDark);
      ch.position.set(cx + Math.cos(a) * 3.2, 0.42, cz + dirToCenter * 0.4 + Math.sin(a) * 1.95);
      g.add(ch);
    }

    const screen = new THREE.Mesh(
      new THREE.BoxGeometry(4.2, 1.65, 0.08),
      new THREE.MeshStandardMaterial({
        color: 0x0f172a,
        emissive: 0xca8a04,
        emissiveIntensity: 0.42,
      }),
    );
    screen.position.set(cx, 1.8, backZ + dirToCenter * 0.1);
    g.add(screen);
  } else if (room.id === 'crisis') {
    // Crisis Command Centre: Large incident display wall + coordination table
    const act = roomActivity.crisis;
    const wall = new THREE.Mesh(
      new THREE.BoxGeometry(5.6, 1.85, 0.1),
      new THREE.MeshStandardMaterial({
        color: 0x2b0a12,
        emissive: 0xe11d48,
        emissiveIntensity: act?.crisis_active ? 1.15 : 0.32,
      }),
    );
    wall.position.set(cx, 1.85, backZ + dirToCenter * 0.12);
    g.add(wall);
    if (act?.crisis_active) alertMeshes.push(wall);

    const cmdTable = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, 0.1, 18), mats.brushedMetal);
    cmdTable.position.set(cx, 0.76, cz + 1.2);
    g.add(cmdTable);
  } else if (room.id === 'reception') {
    // Reception Lobby: Visitor sofas + coffee table + grand company wall
    const sofa = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.72, 0.9), mats.fabricWarm);
    sofa.position.set(cx - 3.2, 0.36, cz - 1.2);
    g.add(sofa);
    const sofa2 = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.72, 0.9), mats.fabricWarm);
    sofa2.position.set(cx + 3.2, 0.36, cz - 1.2);
    g.add(sofa2);
    const brandWall = new THREE.Mesh(new THREE.BoxGeometry(5.2, 2.2, 0.12), mats.woodSlatWall);
    brandWall.position.set(cx, 1.55, backZ - 0.15);
    g.add(brandWall);
  } else if (room.id === 'technology') {
    // Product & Tech Lab: Server racks + extra developer workstations
    for (let i = -1; i <= 1; i++) {
      const rack = new THREE.Mesh(
        new THREE.BoxGeometry(0.7, 2.1, 0.65),
        new THREE.MeshStandardMaterial({ color: 0x1e293b, emissive: 0x0284c7, emissiveIntensity: 0.25 }),
      );
      rack.position.set(cx - 3.6 + i * 0.95, 1.05, backZ - 0.35);
      g.add(rack);
    }
    addExecutiveWorkstation(g, cx + 3.2, cz + 0.5, false, mats, accentHex);
  } else if (room.id === 'cafeteria') {
    // Cafeteria: Warm oak dining tables + espresso counter
    const counter = new THREE.Mesh(new THREE.BoxGeometry(4.4, 0.95, 0.85), mats.walnutWood);
    counter.position.set(cx, 0.48, backZ - 0.5);
    g.add(counter);
    [-2.8, 0, 2.8].forEach((ox) => {
      const tbl = new THREE.Mesh(new THREE.CylinderGeometry(0.75, 0.75, 0.08, 16), mats.oakWood);
      tbl.position.set(cx + ox, 0.74, cz - 0.8);
      g.add(tbl);
    });
  } else if (room.id === 'learning') {
    // Learning & Mentoring Centre: Bookshelves + workshop tables + presentation screen
    addBookshelf(g, cx - 7.5, backZ - 0.35, mats);
    addBookshelf(g, cx + 7.5, backZ - 0.35, mats);
    const screen = new THREE.Mesh(
      new THREE.BoxGeometry(4.4, 1.6, 0.08),
      new THREE.MeshStandardMaterial({ color: 0x071c20, emissive: 0x12b8b0, emissiveIntensity: 0.35 }),
    );
    screen.position.set(cx, 1.85, backZ - 0.15);
    g.add(screen);
  } else {
    // Finance, Marketing, Sales, Operations, HR, Support, Decision Arena, Secretary, Meeting Room:
    // Secondary employee workstation + wall telemetry display + collaboration table
    addExecutiveWorkstation(g, cx - 3.4, cz + dirToCenter * 0.3, isNorth, mats, accentHex);
    const display = new THREE.Mesh(
      new THREE.BoxGeometry(3.4, 1.4, 0.08),
      new THREE.MeshStandardMaterial({ color: 0x0f172a, emissive: accentHex, emissiveIntensity: 0.35 }),
    );
    display.position.set(cx + 2.4, 1.8, backZ + dirToCenter * 0.1);
    g.add(display);
  }

  scene.add(g);
}

export function CompanyHQCanvas({
  controllerRef,
  activeFloor,
  employees,
  roomActivity,
  dayMode,
  paused,
  onPlayerUpdate,
  onInteractEmployee,
  onToggleSit,
  onTogglePause,
  onTelemetry,
}: CompanyHQCanvasProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [webglOk] = useState(() => isWebGLAvailable());

  const onPlayerUpdateRef = useRef(onPlayerUpdate);
  const onInteractRef = useRef(onInteractEmployee);
  const onToggleSitRef = useRef(onToggleSit);
  const onTogglePauseRef = useRef(onTogglePause);
  const onTelemetryRef = useRef(onTelemetry);
  const pausedRef = useRef(paused);

  useEffect(() => { onPlayerUpdateRef.current = onPlayerUpdate; }, [onPlayerUpdate]);
  useEffect(() => { onInteractRef.current = onInteractEmployee; }, [onInteractEmployee]);
  useEffect(() => { onToggleSitRef.current = onToggleSit; }, [onToggleSit]);
  useEffect(() => { onTogglePauseRef.current = onTogglePause; }, [onTogglePause]);
  useEffect(() => { onTelemetryRef.current = onTelemetry; }, [onTelemetry]);
  useEffect(() => { pausedRef.current = paused; }, [paused]);

  useEffect(() => {
    controllerRef.current.updateEmployees(employees);
  }, [controllerRef, employees]);

  useEffect(() => {
    if (!webglOk || !containerRef.current) return;
    const container = containerRef.current;

    const mats = createArchitecturalMaterials(dayMode);
    const signTextures: THREE.Texture[] = [];

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(dayMode ? 0xe8faff : 0x071c20);
    scene.fog = new THREE.FogExp2(dayMode ? 0xe8faff : 0x071c20, 0.008);

    const width = container.clientWidth || 1040;
    const height = container.clientHeight || 580;
    const camera = new THREE.PerspectiveCamera(52, width / height, 0.1, 140);

    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = dayMode ? 1.08 : 0.96;
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    // Warm Architectural Daylight + Interior Recessed Lighting
    const hemi = new THREE.HemisphereLight(
      dayMode ? 0xf3fafc : 0xa8e7f5,
      dayMode ? 0xbdb5a8 : 0x0b262b,
      dayMode ? 1.25 : 0.72,
    );
    scene.add(hemi);

    const sun = new THREE.DirectionalLight(dayMode ? 0xf3fafc : 0xc8f4ff, dayMode ? 1.35 : 0.85);
    sun.position.set(16, 28, 12);
    sun.castShadow = true;
    sun.shadow.mapSize.width = 1024;
    sun.shadow.mapSize.height = 1024;
    scene.add(sun);

    const fill = new THREE.DirectionalLight(0xe0f2fe, dayMode ? 0.45 : 0.35);
    fill.position.set(-14, 14, -12);
    scene.add(fill);

    // Central Marble Corridor Floor (spans entire floor x = -18..18, z = -3..3)
    const corridor = new THREE.Mesh(new THREE.BoxGeometry(36.4, 0.12, 6.2), mats.marbleCorridor);
    corridor.position.set(0, -0.06, 0);
    corridor.receiveShadow = true;
    scene.add(corridor);

    // Elevator & Staircase Lobby at West & East ends of the corridor
    [-17.8, 17.8].forEach((ex) => {
      const elevWall = new THREE.Mesh(new THREE.BoxGeometry(0.3, 3.4, 6.2), mats.plasterWall);
      elevWall.position.set(ex, 1.7, 0);
      scene.add(elevWall);
      const elevDoor = new THREE.Mesh(new THREE.BoxGeometry(0.14, 2.5, 2.2), mats.brushedMetal);
      elevDoor.position.set(ex + (ex < 0 ? 0.15 : -0.15), 1.25, 0);
      scene.add(elevDoor);
    });

    // Corridor ceiling recessed LED light strips
    for (let lx = -12; lx <= 12; lx += 6) {
      const strip = new THREE.Mesh(
        new THREE.BoxGeometry(2.6, 0.06, 0.4),
        new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfffbeb, emissiveIntensity: 0.9 }),
      );
      strip.position.set(lx, 3.45, 0);
      scene.add(strip);
    }

    // Build all Physically Separate, Enclosed Office Cabins for the Active Floor!
    const floorRooms = HQ_ROOMS.filter((r) => r.floor === activeFloor);
    const alertMeshes: THREE.Mesh[] = [];
    const wallH = 3.4;
    const wallT = 0.22;

    floorRooms.forEach((room) => {
      const [cx, cz] = room.center;
      const [rw, rd] = room.size;
      const minX = cx - rw / 2;
      const maxX = cx + rw / 2;
      const minZ = cz - rd / 2;
      const maxZ = cz + rd / 2;

      // Distinct Room Flooring (Walnut Wood / Marble / Office Carpet)
      const fMat =
        room.floorStyle === 'wood'
          ? mats.woodFloor
          : room.floorStyle === 'marble'
            ? mats.marbleCorridor
            : mats.carpetOffice;
      const floorMesh = new THREE.Mesh(new THREE.BoxGeometry(rw, 0.12, rd), fMat);
      floorMesh.position.set(cx, -0.06, cz);
      floorMesh.receiveShadow = true;
      scene.add(floorMesh);

      // Left & Right solid plaster dividing walls
      const leftWall = new THREE.Mesh(new THREE.BoxGeometry(wallT, wallH, rd), mats.plasterWall);
      leftWall.position.set(minX, wallH / 2, cz);
      leftWall.castShadow = true;
      leftWall.receiveShadow = true;
      scene.add(leftWall);

      const rightWall = new THREE.Mesh(new THREE.BoxGeometry(wallT, wallH, rd), mats.plasterWall);
      rightWall.position.set(maxX, wallH / 2, cz);
      rightWall.castShadow = true;
      rightWall.receiveShadow = true;
      scene.add(rightWall);

      // Exterior back wall with panoramic daylight window!
      const backZ = room.side === 'north' ? minZ : maxZ;
      const lowWall = new THREE.Mesh(new THREE.BoxGeometry(rw, 1.0, wallT), mats.plasterWall);
      lowWall.position.set(cx, 0.5, backZ);
      scene.add(lowWall);

      const topWall = new THREE.Mesh(new THREE.BoxGeometry(rw, 0.55, wallT), mats.plasterWall);
      topWall.position.set(cx, wallH - 0.275, backZ);
      scene.add(topWall);

      const windowPane = new THREE.Mesh(new THREE.BoxGeometry(rw - 0.4, wallH - 1.55, 0.06), mats.glassPartition);
      windowPane.position.set(cx, 1.0 + (wallH - 1.55) / 2, backZ);
      scene.add(windowPane);

      // Corridor-facing Glass Curtain Wall with Brushed Aluminum Mullions & Open Walkable Doorway!
      const frontZ = room.side === 'north' ? maxZ : minZ;
      const doorLeft = room.doorX - DOOR_HALF_WIDTH;
      const doorRight = room.doorX + DOOR_HALF_WIDTH;

      if (doorLeft > minX + 0.2) {
        const segW = doorLeft - minX;
        const glass = new THREE.Mesh(new THREE.BoxGeometry(segW, wallH - 0.4, 0.08), mats.glassPartition);
        glass.position.set(minX + segW / 2, (wallH - 0.4) / 2, frontZ);
        scene.add(glass);
        const mullion = new THREE.Mesh(new THREE.BoxGeometry(segW, 0.14, 0.18), mats.brushedMetal);
        mullion.position.set(minX + segW / 2, wallH - 0.35, frontZ);
        scene.add(mullion);
      }
      if (doorRight < maxX - 0.2) {
        const segW = maxX - doorRight;
        const glass = new THREE.Mesh(new THREE.BoxGeometry(segW, wallH - 0.4, 0.08), mats.glassPartition);
        glass.position.set(doorRight + segW / 2, (wallH - 0.4) / 2, frontZ);
        scene.add(glass);
        const mullion = new THREE.Mesh(new THREE.BoxGeometry(segW, 0.14, 0.18), mats.brushedMetal);
        mullion.position.set(doorRight + segW / 2, wallH - 0.35, frontZ);
        scene.add(mullion);
      }

      // Doorway transom header + Crisp Department Signage Plate above entrance!
      const header = new THREE.Mesh(new THREE.BoxGeometry(rw, 0.42, 0.2), mats.plasterWall);
      header.position.set(cx, wallH - 0.21, frontZ);
      scene.add(header);

      const signTex = makeRoomSignTexture(room.label, room.department, room.accent);
      signTextures.push(signTex);
      const signFaceZ = frontZ + (room.side === 'north' ? 0.12 : -0.12);
      const signMesh = new THREE.Mesh(
        new THREE.PlaneGeometry(2.5, 0.52),
        new THREE.MeshBasicMaterial({ map: signTex, side: THREE.DoubleSide }),
      );
      signMesh.position.set(room.doorX, wallH - 0.25, signFaceZ);
      if (room.side === 'south') signMesh.rotation.y = Math.PI;
      scene.add(signMesh);

      // Furnish the enclosed cabin!
      furnishRoom(scene, room, mats, roomActivity, alertMeshes);
    });

    // Render Live PostgreSQL Employees assigned to the Active Floor
    const empMeshes: Array<{ group: THREE.Group; phase: number }> = [];
    const roomCounts: Record<string, number> = {};
    employees.forEach((emp, idx) => {
      const key = emp.role_key === 'ceo_advisor' ? 'secretary' : emp.room_id;
      const c = roomCounts[key] ?? 0;
      roomCounts[key] = c + 1;
      const pos = getEmployeeRoomAndPos(emp, c);
      if (pos.floor !== activeFloor) return;

      const eg = new THREE.Group();
      eg.position.set(pos.x, 0, pos.z);

      const colHex = new THREE.Color(emp.avatar_color || '#0d9488').getHex();
      const torso = new THREE.Mesh(
        new THREE.CapsuleGeometry(0.24, 0.62, 6, 10),
        new THREE.MeshStandardMaterial({ color: colHex, roughness: 0.45 }),
      );
      torso.position.y = 0.92;
      torso.castShadow = true;
      eg.add(torso);

      const head = new THREE.Mesh(
        new THREE.SphereGeometry(0.21, 12, 12),
        new THREE.MeshStandardMaterial({ color: 0xf1c27d, roughness: 0.5 }),
      );
      head.position.y = 1.62;
      head.castShadow = true;
      eg.add(head);

      const ringColor =
        emp.work_status === 'crisis_response'
          ? 0xe11d48
          : emp.work_status === 'waiting_for_founder' || emp.work_status === 'in_meeting'
            ? 0xd97706
            : 0x059669;
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(0.46, 0.58, 24),
        new THREE.MeshBasicMaterial({ color: ringColor, side: THREE.DoubleSide, transparent: true, opacity: 0.72 }),
      );
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = 0.04;
      eg.add(ring);

      scene.add(eg);
      empMeshes.push({ group: eg, phase: idx * 0.9 });
    });

    // Articulated Third-Person Founder 3D Character
    const founder = new THREE.Group();
    const blazerMat = new THREE.MeshStandardMaterial({ color: 0x1e3a8a, roughness: 0.4 });
    const pantsMat = new THREE.MeshStandardMaterial({ color: 0x1f2937, roughness: 0.6 });
    const skinMat = new THREE.MeshStandardMaterial({ color: 0xf1c27d, roughness: 0.5 });

    const body = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.72, 0.28), blazerMat);
    body.position.y = 1.02;
    body.castShadow = true;
    founder.add(body);

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.22, 14, 14), skinMat);
    head.position.y = 1.62;
    head.castShadow = true;
    founder.add(head);

    const leftLeg = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.64, 0.18), pantsMat);
    leftLeg.position.set(-0.13, 0.34, 0);
    founder.add(leftLeg);

    const rightLeg = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.64, 0.18), pantsMat);
    rightLeg.position.set(0.13, 0.34, 0);
    founder.add(rightLeg);

    const leftArm = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.56, 0.14), blazerMat);
    leftArm.position.set(-0.34, 1.0, 0);
    founder.add(leftArm);

    const rightArm = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.56, 0.14), blazerMat);
    rightArm.position.set(0.34, 1.0, 0);
    founder.add(rightArm);

    scene.add(founder);

    // Controls
    const keys = new Set<string>();
    const isTypingInDom = (el: EventTarget | null) => {
      if (!(el instanceof HTMLElement)) return false;
      const tag = el.tagName.toLowerCase();
      return tag === 'input' || tag === 'textarea' || tag === 'select' || el.isContentEditable;
    };

    const onKeyDown = (e: KeyboardEvent) => {
      if (isTypingInDom(e.target)) return;
      if (e.code === 'Escape') {
        onTogglePauseRef.current();
        return;
      }
      if (pausedRef.current) return;
      keys.add(e.code);
      if (e.code === 'Space') {
        e.preventDefault();
        if (controllerRef.current.jump()) soundEngine.play('jump');
      } else if (e.code === 'KeyF') {
        e.preventDefault();
        const res = controllerRef.current.toggleSit();
        soundEngine.play('interact');
        onToggleSitRef.current(res.seated, res.roomId);
      } else if (e.code === 'KeyE') {
        const empId = controllerRef.current.player.nearbyEmployeeId;
        if (empId) {
          soundEngine.play('interact');
          controllerRef.current.setTalking(true);
          onInteractRef.current(empId);
        }
      }
    };
    const onKeyUp = (e: KeyboardEvent) => keys.delete(e.code);

    let dragging = false;
    let lastX = 0;
    let camDist = 6.2;
    const onMouseDown = (e: MouseEvent) => {
      dragging = true;
      lastX = e.clientX;
    };
    const onMouseMove = (e: MouseEvent) => {
      if (!dragging || pausedRef.current) return;
      const dx = e.clientX - lastX;
      lastX = e.clientX;
      controllerRef.current.player.cameraYaw -= dx * 0.006;
    };
    const onMouseUp = () => {
      dragging = false;
    };
    const onWheel = (e: WheelEvent) => {
      camDist = Math.max(3.5, Math.min(11.0, camDist + e.deltaY * 0.005));
    };

    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);
    renderer.domElement.addEventListener('mousedown', onMouseDown);
    renderer.domElement.addEventListener('wheel', onWheel, { passive: true });
    window.addEventListener('mousemove', onMouseMove);
    window.addEventListener('mouseup', onMouseUp);

    const onResize = () => {
      if (!container) return;
      const w = container.clientWidth || 1040;
      const nh = container.clientHeight || 580;
      camera.aspect = w / nh;
      camera.updateProjectionMatrix();
      renderer.setSize(w, nh);
    };
    window.addEventListener('resize', onResize);

    // Loop + Telemetry
    let rafId = 0;
    let lastTime = performance.now();
    let hudTimer = 0;
    let frames = 0;
    let lastMeasure = performance.now();

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const now = performance.now();
      const dt = Math.min(0.05, (now - lastTime) / 1000);
      lastTime = now;

      if (!pausedRef.current) {
        const forward = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0);
        const right = (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0);
        const sprint = keys.has('ShiftLeft') || keys.has('ShiftRight');

        const p = controllerRef.current.step(dt, { forward, right, sprint });

        const seatedDrop = p.posture === 'sitting' || p.posture === 'typing' ? -0.26 : 0;
        founder.position.set(p.x, p.y + seatedDrop, p.z);
        founder.rotation.y = p.facingYaw;

        const t = now * 0.009;
        if (p.posture === 'walking' || p.posture === 'running') {
          const amp = p.posture === 'running' ? 0.8 : 0.48;
          leftLeg.rotation.x = Math.sin(t * (p.posture === 'running' ? 1.5 : 1)) * amp;
          rightLeg.rotation.x = -leftLeg.rotation.x;
          leftArm.rotation.x = -leftLeg.rotation.x * 0.75;
          rightArm.rotation.x = leftLeg.rotation.x * 0.75;
        } else if (p.posture === 'typing' || p.posture === 'sitting') {
          leftLeg.rotation.x = -1.25;
          rightLeg.rotation.x = -1.25;
          leftArm.rotation.x = -0.95 + Math.sin(t * 2.5) * 0.14;
          rightArm.rotation.x = -0.95 - Math.sin(t * 2.5) * 0.14;
        } else if (p.posture === 'talking') {
          leftLeg.rotation.x = 0;
          rightLeg.rotation.x = 0;
          leftArm.rotation.x = -0.35 + Math.sin(t * 1.4) * 0.18;
          rightArm.rotation.x = -0.45 - Math.sin(t * 1.4) * 0.18;
        } else {
          leftLeg.rotation.x *= 0.85;
          rightLeg.rotation.x *= 0.85;
          leftArm.rotation.x *= 0.85;
          rightArm.rotation.x *= 0.85;
        }

        // Indoor-aware third-person camera clamped inside building bounds
        const targetCamX = Math.max(-17.0, Math.min(17.0, p.x + Math.sin(p.cameraYaw) * camDist));
        const targetCamZ = Math.max(-11.2, Math.min(11.2, p.z + Math.cos(p.cameraYaw) * camDist));
        camera.position.x += (targetCamX - camera.position.x) * 0.14;
        camera.position.y += (p.y + 3.2 - camera.position.y) * 0.14;
        camera.position.z += (targetCamZ - camera.position.z) * 0.14;
        camera.lookAt(p.x, p.y + 1.35, p.z);

        empMeshes.forEach((em) => {
          em.group.position.y = Math.sin(now * 0.003 + em.phase) * 0.03;
        });

        alertMeshes.forEach((m) => {
          const mat = m.material as THREE.MeshStandardMaterial;
          mat.emissiveIntensity = 0.65 + Math.sin(now * 0.008) * 0.5;
        });

        hudTimer += dt;
        if (hudTimer >= 0.12) {
          hudTimer = 0;
          onPlayerUpdateRef.current({ ...p });
        }
      }

      renderer.render(scene, camera);
      frames++;
      if (now - lastMeasure >= 900) {
        onTelemetryRef.current?.({
          fps: Math.round((frames * 1000) / (now - lastMeasure)),
          drawCalls: renderer.info.render.calls,
          triangles: renderer.info.render.triangles,
        });
        frames = 0;
        lastMeasure = now;
      }
    };
    animate();

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
      renderer.domElement.removeEventListener('mousedown', onMouseDown);
      renderer.domElement.removeEventListener('wheel', onWheel);
      window.removeEventListener('mousemove', onMouseMove);
      window.removeEventListener('mouseup', onMouseUp);
      window.removeEventListener('resize', onResize);
      signTextures.forEach((t) => t.dispose());
      mats.dispose();
      renderer.dispose();
      try {
        renderer.forceContextLoss();
      } catch {
        // ignore if context already lost
      }
      if (renderer.domElement.parentNode) {
        renderer.domElement.parentNode.removeChild(renderer.domElement);
      }
    };
  }, [webglOk, controllerRef, activeFloor, employees, roomActivity, dayMode]);

  if (!webglOk) {
    return (
      <div className="flex h-[560px] items-center justify-center rounded-2xl border border-white/10 bg-[#071c20] p-6 text-center text-sm text-[#b7ccd1]">
        WebGL is unavailable. Use the Workstation Terminal and Floor/Room buttons to operate your startup.
      </div>
    );
  }

  return <div ref={containerRef} className="h-[580px] w-full cursor-grab overflow-hidden rounded-3xl active:cursor-grabbing" />;
}
