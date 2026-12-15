import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import type { RoomActivityStatus } from '../../../api/company';
import type { HQTheme } from '../../../api/game';
import { isWebGLAvailable } from '../core/sceneUtils';

export interface MiniatureBuildingDef {
  id: string;
  roomId: string;
  name: string;
  department: string;
  description: string;
  accentColor: string;
  position: [number, number, number];
  footprint: [number, number]; // width, depth
  floors: number;
  arenaRoute: string;
  interiorType:
    | 'hq'
    | 'boardroom'
    | 'crisis'
    | 'decision'
    | 'finance'
    | 'marketing'
    | 'sales'
    | 'technology'
    | 'operations'
    | 'hr'
    | 'learning';
}

export const ELEVEN_CAMPUS_ARENAS: MiniatureBuildingDef[] = [
  {
    id: 'hq',
    roomId: 'hq',
    name: 'Executive Headquarters',
    department: 'CEO Office & Reception',
    description: 'Founder office, CEO suite, executive reception, and company strategy terminal.',
    accentColor: '#20d6c9',
    position: [0, 0, 0],
    footprint: [4.2, 3.8],
    floors: 3,
    arenaRoute: '/play/hq?room=hq',
    interiorType: 'hq',
  },
  {
    id: 'boardroom',
    roomId: 'boardroom',
    name: 'Executive Boardroom',
    department: 'Investor & Board Meetings',
    description: 'Glass pavilion with oval conference table, executive chairs, and investor presentation wall.',
    accentColor: '#38e8da',
    position: [5.4, 0, -2.4],
    footprint: [3.4, 2.8],
    floors: 2,
    arenaRoute: '/play/hq?room=boardroom',
    interiorType: 'boardroom',
  },
  {
    id: 'crisis',
    roomId: 'crisis',
    name: 'Crisis Command Room',
    department: 'Emergency & Risk Response',
    description: 'Dedicated incident command center with red-alert beacons, risk monitors, and emergency desks.',
    accentColor: '#FF647C',
    position: [5.4, 0, 2.4],
    footprint: [3.2, 2.8],
    floors: 2,
    arenaRoute: '/play/hq?room=crisis',
    interiorType: 'crisis',
  },
  {
    id: 'operations',
    roomId: 'operations',
    name: 'Decision Arena',
    department: 'Strategy & Operations',
    description: 'Interactive holographic strategy table, scenario display walls, and business planning stations.',
    accentColor: '#FB923C',
    position: [-5.4, 0, 2.4],
    footprint: [3.4, 2.8],
    floors: 2,
    arenaRoute: '/play/hq?room=operations',
    interiorType: 'decision',
  },
  {
    id: 'finance',
    roomId: 'finance',
    name: 'Finance Arena',
    department: 'Cash Flow & Budgeting',
    description: 'Cash-flow control room, accounting terminals, burn-rate walls, and financial review room.',
    accentColor: '#20d6c9',
    position: [-5.4, 0, -2.4],
    footprint: [3.4, 2.8],
    floors: 2,
    arenaRoute: '/play/hq?room=finance',
    interiorType: 'finance',
  },
  {
    id: 'marketing',
    roomId: 'marketing',
    name: 'Marketing Arena',
    department: 'Campaigns & Growth Studio',
    description: 'Creative studio with campaign planning desks, ad screens, and customer analytics displays.',
    accentColor: '#38e8da',
    position: [-5.6, 0, -6.8],
    footprint: [3.2, 2.6],
    floors: 2,
    arenaRoute: '/play/hq?room=marketing',
    interiorType: 'marketing',
  },
  {
    id: 'sales',
    roomId: 'sales',
    name: 'Sales Department',
    department: 'CRM & Lead Negotiations',
    description: 'CRM workstations, negotiation lounge, customer meeting pods, and pipeline display.',
    accentColor: '#F59E0B',
    position: [0, 0, -6.8],
    footprint: [3.2, 2.6],
    floors: 2,
    arenaRoute: '/play/hq?room=sales',
    interiorType: 'sales',
  },
  {
    id: 'technology',
    roomId: 'technology',
    name: 'Product & Technology Lab',
    department: 'Engineering & Testing',
    description: 'Product workstations, server racks, QA testing lab, and technology demonstration area.',
    accentColor: '#a8e7f5',
    position: [5.6, 0, -6.8],
    footprint: [3.2, 2.6],
    floors: 2,
    arenaRoute: '/play/hq?room=technology',
    interiorType: 'technology',
  },
  {
    id: 'logistics',
    roomId: 'operations',
    name: 'Operations & Logistics Hub',
    department: 'Fulfillment & Suppliers',
    description: 'Inventory racks, supplier management console, quality station, and dispatch dock.',
    accentColor: '#F97316',
    position: [-5.6, 0, 6.8],
    footprint: [3.2, 2.6],
    floors: 1,
    arenaRoute: '/play/hq?room=operations',
    interiorType: 'operations',
  },
  {
    id: 'hr',
    roomId: 'hr',
    name: 'Human Resources Pavilion',
    department: 'People, Hiring & Culture',
    description: 'Interview room, recruitment desks, employee collaboration lounge, and morale hub.',
    accentColor: '#F472B6',
    position: [0, 0, 6.8],
    footprint: [3.2, 2.6],
    floors: 1,
    arenaRoute: '/play/hq?room=hr',
    interiorType: 'hr',
  },
  {
    id: 'learning',
    roomId: 'learning',
    name: 'Learning & Mentoring Center',
    department: 'AI Mentors & Frameworks',
    description: 'Business Mentor hall, specialist advisor offices, and interactive framework workshop.',
    accentColor: '#38e8da',
    position: [5.6, 0, 6.8],
    footprint: [3.2, 2.6],
    floors: 2,
    arenaRoute: '/play/hq?room=learning',
    interiorType: 'learning',
  },
];

const HQ_THEME_HEX: Record<HQTheme, string> = {
  emerald: '#20d6c9',
  cyan: '#a8e7f5',
  violet: '#20d6c9',
  gold: '#38e8da',
};

export interface MiniatureTelemetry {
  fps: number;
  drawCalls: number;
  triangles: number;
}

interface RealisticMiniatureCampusProps {
  hqTier: number;
  hqTheme: HQTheme;
  dayMode: boolean;
  roomActivity: Record<string, RoomActivityStatus>;
  selectedBuildingId: string | null;
  onSelectBuilding: (b: MiniatureBuildingDef) => void;
  onTelemetry?: (t: MiniatureTelemetry) => void;
  height?: number;
  resetSignal?: number;
}

function addDeskWithChairAndMonitor(
  parent: THREE.Group,
  x: number,
  y: number,
  z: number,
  screenColor: number,
  personColor?: number,
) {
  const deskMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.45 });
  const legMat = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.6 });
  const screenMat = new THREE.MeshStandardMaterial({
    color: screenColor,
    emissive: screenColor,
    emissiveIntensity: 0.7,
    roughness: 0.2,
  });

  const desk = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.06, 0.38), deskMat);
  desk.position.set(x, y + 0.34, z);
  parent.add(desk);

  const monitor = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.2, 0.04), screenMat);
  monitor.position.set(x, y + 0.48, z - 0.1);
  parent.add(monitor);

  const chair = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.24, 0.26), legMat);
  chair.position.set(x, y + 0.18, z + 0.28);
  parent.add(chair);

  if (personColor !== undefined) {
    const body = new THREE.Mesh(
      new THREE.CylinderGeometry(0.1, 0.12, 0.28, 8),
      new THREE.MeshStandardMaterial({ color: personColor, roughness: 0.4 }),
    );
    body.position.set(x, y + 0.36, z + 0.26);
    parent.add(body);

    const head = new THREE.Mesh(
      new THREE.SphereGeometry(0.09, 10, 10),
      new THREE.MeshStandardMaterial({ color: 0xf1c27d, roughness: 0.5 }),
    );
    head.position.set(x, y + 0.56, z + 0.26);
    parent.add(head);
  }
}

function populateArenaInterior(
  group: THREE.Group,
  def: MiniatureBuildingDef,
  floorY: number,
  accentHex: number,
) {
  if (def.interiorType === 'boardroom') {
    // Oval conference table + 6 chairs + presentation wall
    const table = new THREE.Mesh(
      new THREE.CylinderGeometry(0.95, 0.95, 0.08, 18),
      new THREE.MeshStandardMaterial({ color: 0x5c3a21, roughness: 0.35, metalness: 0.15 }),
    );
    table.scale.set(1.25, 1, 0.72);
    table.position.set(0, floorY + 0.34, 0.1);
    group.add(table);

    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      const cx = Math.cos(a) * 1.15;
      const cz = Math.sin(a) * 0.78 + 0.1;
      const person = new THREE.Mesh(
        new THREE.CylinderGeometry(0.09, 0.11, 0.3, 8),
        new THREE.MeshStandardMaterial({ color: i === 0 ? 0x38e8da : 0x64748b }),
      );
      person.position.set(cx, floorY + 0.34, cz);
      group.add(person);
      const head = new THREE.Mesh(
        new THREE.SphereGeometry(0.08, 8, 8),
        new THREE.MeshStandardMaterial({ color: 0xf1c27d }),
      );
      head.position.set(cx, floorY + 0.54, cz);
      group.add(head);
    }

    const screen = new THREE.Mesh(
      new THREE.BoxGeometry(1.9, 0.65, 0.06),
      new THREE.MeshStandardMaterial({ color: 0x0f172a, emissive: 0x38e8da, emissiveIntensity: 0.45 }),
    );
    screen.position.set(0, floorY + 0.62, -1.15);
    group.add(screen);
  } else if (def.interiorType === 'crisis') {
    // Emergency command ring + large crimson incident display wall
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(0.75, 0.14, 8, 20),
      new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.4 }),
    );
    ring.rotation.x = Math.PI / 2;
    ring.position.set(0, floorY + 0.34, 0.15);
    group.add(ring);

    const incidentWall = new THREE.Mesh(
      new THREE.BoxGeometry(2.1, 0.72, 0.08),
      new THREE.MeshStandardMaterial({ color: 0x450a0a, emissive: 0xff647c, emissiveIntensity: 0.85 }),
    );
    incidentWall.position.set(0, floorY + 0.64, -1.15);
    group.add(incidentWall);

    addDeskWithChairAndMonitor(group, -0.8, floorY, 0.65, 0xff647c, 0xff647c);
    addDeskWithChairAndMonitor(group, 0.8, floorY, 0.65, 0xff647c, 0x20d6c9);
  } else if (def.interiorType === 'decision') {
    // Central holographic strategy table + planning stations
    const holoBase = new THREE.Mesh(
      new THREE.BoxGeometry(1.2, 0.34, 0.85),
      new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.4 }),
    );
    holoBase.position.set(0, floorY + 0.2, 0);
    group.add(holoBase);

    const holoTop = new THREE.Mesh(
      new THREE.BoxGeometry(1.05, 0.06, 0.72),
      new THREE.MeshStandardMaterial({ color: 0xfb923c, emissive: 0xfb923c, emissiveIntensity: 0.9 }),
    );
    holoTop.position.set(0, floorY + 0.4, 0);
    group.add(holoTop);

    addDeskWithChairAndMonitor(group, -1.0, floorY, -0.7, 0xfb923c, 0x38bdf8);
    addDeskWithChairAndMonitor(group, 1.0, floorY, -0.7, 0x20d6c9, 0x20d6c9);
  } else if (def.interiorType === 'technology') {
    // Server racks + engineering dual-monitor desks
    for (let i = -1; i <= 1; i++) {
      const rack = new THREE.Mesh(
        new THREE.BoxGeometry(0.42, 0.92, 0.38),
        new THREE.MeshStandardMaterial({ color: 0x0f172a, emissive: 0x38bdf8, emissiveIntensity: 0.35 }),
      );
      rack.position.set(i * 0.75, floorY + 0.48, -0.9);
      group.add(rack);
    }
    addDeskWithChairAndMonitor(group, -0.75, floorY, 0.45, 0x38bdf8, 0x38bdf8);
    addDeskWithChairAndMonitor(group, 0.75, floorY, 0.45, 0x38bdf8, 0x20d6c9);
  } else if (def.interiorType === 'operations') {
    // Inventory shelves + dispatch console
    for (let i = -1; i <= 1; i++) {
      const shelf = new THREE.Mesh(
        new THREE.BoxGeometry(0.65, 0.75, 0.34),
        new THREE.MeshStandardMaterial({ color: 0x92400e, roughness: 0.65 }),
      );
      shelf.position.set(i * 0.85, floorY + 0.4, -0.82);
      group.add(shelf);
    }
    addDeskWithChairAndMonitor(group, 0, floorY, 0.48, 0xf97316, 0xfb923c);
  } else {
    // Finance, Marketing, Sales, HR, HQ, Learning: multi-workstation cutaway floor + accent telemetry wall
    const wall = new THREE.Mesh(
      new THREE.BoxGeometry(def.footprint[0] * 0.62, 0.62, 0.06),
      new THREE.MeshStandardMaterial({ color: 0x0f172a, emissive: accentHex, emissiveIntensity: 0.55 }),
    );
    wall.position.set(0, floorY + 0.58, -def.footprint[1] / 2 + 0.25);
    group.add(wall);

    addDeskWithChairAndMonitor(group, -0.85, floorY, 0.3, accentHex, accentHex);
    addDeskWithChairAndMonitor(group, 0.85, floorY, 0.3, accentHex, 0x94a3b8);
  }
}

export function RealisticMiniatureCampus({
  hqTier,
  hqTheme,
  dayMode,
  roomActivity,
  selectedBuildingId,
  onSelectBuilding,
  onTelemetry,
  height = 520,
  resetSignal = 0,
}: RealisticMiniatureCampusProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [webglOk] = useState(() => isWebGLAvailable());
  const onSelectRef = useRef(onSelectBuilding);
  const onTelemetryRef = useRef(onTelemetry);
  const cameraTargetRef = useRef<{ pos: THREE.Vector3; lookAt: THREE.Vector3 } | null>(null);

  useEffect(() => {
    onSelectRef.current = onSelectBuilding;
  }, [onSelectBuilding]);
  useEffect(() => {
    onTelemetryRef.current = onTelemetry;
  }, [onTelemetry]);

  // Smooth camera focus when selectedBuildingId changes
  useEffect(() => {
    if (!selectedBuildingId) return;
    const found = ELEVEN_CAMPUS_ARENAS.find((b) => b.id === selectedBuildingId);
    if (!found) return;
    const [bx, , bz] = found.position;
    cameraTargetRef.current = {
      pos: new THREE.Vector3(bx + 6.5, 6.4, bz + 7.2),
      lookAt: new THREE.Vector3(bx, 1.1, bz),
    };
  }, [selectedBuildingId]);

  useEffect(() => {
    if (resetSignal > 0) {
      cameraTargetRef.current = {
        pos: new THREE.Vector3(16.5, 14.5, 17.5),
        lookAt: new THREE.Vector3(0, 0.8, 0),
      };
    }
  }, [resetSignal]);

  useEffect(() => {
    if (!webglOk || !containerRef.current) return;
    const container = containerRef.current;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(dayMode ? 0xdbeafe : 0x071c20);
    scene.fog = new THREE.FogExp2(dayMode ? 0xdbeafe : 0x071c20, 0.014);

    const width = container.clientWidth || 960;
    const h = container.clientHeight || height;
    const camera = new THREE.PerspectiveCamera(42, width / h, 0.1, 140);
    camera.position.set(16.5, 14.5, 17.5);

    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setSize(width, h);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = dayMode ? 1.12 : 1.05;
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.maxPolarAngle = Math.PI / 2.15;
    controls.minDistance = 6.5;
    controls.maxDistance = 36;
    controls.target.set(0, 0.8, 0);

    // Cancel camera fly-to if user drags manually
    controls.addEventListener('start', () => {
      cameraTargetRef.current = null;
    });

    // Physically based lighting
    const hemi = new THREE.HemisphereLight(
      dayMode ? 0xffffff : 0x12b8b0,
      dayMode ? 0x64748b : 0x0f172a,
      dayMode ? 1.25 : 0.72,
    );
    scene.add(hemi);

    const sun = new THREE.DirectionalLight(dayMode ? 0xfffbeb : 0xa5b4fc, dayMode ? 1.65 : 1.15);
    sun.position.set(18, 26, 14);
    sun.castShadow = true;
    sun.shadow.mapSize.width = 1024;
    sun.shadow.mapSize.height = 1024;
    sun.shadow.camera.near = 2;
    sun.shadow.camera.far = 65;
    sun.shadow.camera.left = -18;
    sun.shadow.camera.right = 18;
    sun.shadow.camera.top = 18;
    sun.shadow.camera.bottom = -18;
    scene.add(sun);

    const fill = new THREE.DirectionalLight(0x38e8da, dayMode ? 0.35 : 0.55);
    fill.position.set(-14, 10, -14);
    scene.add(fill);

    // Architectural diorama plinth base
    const plinth = new THREE.Mesh(
      new THREE.BoxGeometry(23.5, 0.7, 21.5),
      new THREE.MeshStandardMaterial({ color: dayMode ? 0x94a3b8 : 0x111827, roughness: 0.75 }),
    );
    plinth.position.y = -0.35;
    plinth.receiveShadow = true;
    scene.add(plinth);

    // Green landscaped campus lawn
    const lawn = new THREE.Mesh(
      new THREE.BoxGeometry(22.4, 0.08, 20.4),
      new THREE.MeshStandardMaterial({ color: dayMode ? 0x2f6f4e : 0x112b26, roughness: 0.9 }),
    );
    lawn.position.y = 0.04;
    lawn.receiveShadow = true;
    scene.add(lawn);

    // Paved roads & central plaza
    const roadMat = new THREE.MeshStandardMaterial({ color: dayMode ? 0x475569 : 0x1e293b, roughness: 0.82 });
    const hRoad = new THREE.Mesh(new THREE.BoxGeometry(22.2, 0.1, 1.8), roadMat);
    hRoad.position.set(0, 0.06, -4.6);
    hRoad.receiveShadow = true;
    scene.add(hRoad);

    const hRoad2 = new THREE.Mesh(new THREE.BoxGeometry(22.2, 0.1, 1.8), roadMat);
    hRoad2.position.set(0, 0.06, 4.6);
    hRoad2.receiveShadow = true;
    scene.add(hRoad2);

    const vRoad1 = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.1, 20.2), roadMat);
    vRoad1.position.set(-2.9, 0.06, 0);
    scene.add(vRoad1);

    const vRoad2 = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.1, 20.2), roadMat);
    vRoad2.position.set(2.9, 0.06, 0);
    scene.add(vRoad2);

    // Parking lot on west edge with miniature parked cars
    const parking = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.1, 5.2), roadMat);
    parking.position.set(-9.5, 0.06, 0);
    scene.add(parking);

    const carColors = [0x38bdf8, 0x38e8da, 0xff647c, 0x20d6c9];
    carColors.forEach((col, i) => {
      const car = new THREE.Mesh(
        new THREE.BoxGeometry(0.95, 0.3, 0.52),
        new THREE.MeshStandardMaterial({ color: col, roughness: 0.3, metalness: 0.4 }),
      );
      car.position.set(-9.5, 0.26, -1.7 + i * 1.15);
      car.castShadow = true;
      scene.add(car);
    });

    // Landscaped trees around perimeter
    const treePositions: [number, number][] = [
      [-9.4, -7.8],
      [-9.4, 7.8],
      [9.4, -7.8],
      [9.4, 7.8],
      [9.4, 0],
      [-2.8, -9.2],
      [2.8, -9.2],
      [-2.8, 9.2],
      [2.8, 9.2],
    ];
    const trunkMat = new THREE.MeshStandardMaterial({ color: 0x5c3a21, roughness: 0.9 });
    const leafMat = new THREE.MeshStandardMaterial({ color: dayMode ? 0x15803d : 0x14532d, roughness: 0.8 });
    treePositions.forEach(([tx, tz]) => {
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.14, 0.65, 6), trunkMat);
      trunk.position.set(tx, 0.4, tz);
      trunk.castShadow = true;
      scene.add(trunk);

      const crown = new THREE.Mesh(new THREE.SphereGeometry(0.52, 8, 8), leafMat);
      crown.position.set(tx, 0.95, tz);
      crown.castShadow = true;
      scene.add(crown);
    });

    // Build all 11 Cutaway Multi-Floor Buildings with Recognizable Interiors
    const clickableMeshes: THREE.Object3D[] = [];
    const alertBeacons: THREE.Mesh[] = [];
    const meetingRings: THREE.Mesh[] = [];

    const hqAccent = HQ_THEME_HEX[hqTheme] ?? '#20d6c9';

    ELEVEN_CAMPUS_ARENAS.forEach((def) => {
      const bGroup = new THREE.Group();
      bGroup.position.set(def.position[0], 0.1, def.position[2]);

      const accentStr = def.id === 'hq' ? hqAccent : def.accentColor;
      const accentHex = new THREE.Color(accentStr).getHex();
      const floors = def.id === 'hq' ? Math.max(2, Math.min(5, hqTier + 1)) : def.floors;
      const floorH = 1.15;
      const [fw, fd] = def.footprint;

      const slabMat = new THREE.MeshStandardMaterial({
        color: dayMode ? 0xe2e8f0 : 0x1e293b,
        roughness: 0.55,
        metalness: 0.15,
      });
      const colMat = new THREE.MeshStandardMaterial({ color: dayMode ? 0x64748b : 0x334155, roughness: 0.4 });
      const glassMat = new THREE.MeshPhysicalMaterial({
        color: dayMode ? 0xbae6fd : 0x1e3a5f,
        transparent: true,
        opacity: 0.28,
        roughness: 0.1,
        metalness: 0.1,
        transmission: 0.4,
      });

      for (let f = 0; f < floors; f++) {
        const fy = f * floorH;
        // Concrete floor slab
        const slab = new THREE.Mesh(new THREE.BoxGeometry(fw, 0.12, fd), slabMat);
        slab.position.y = fy + 0.06;
        slab.receiveShadow = true;
        slab.castShadow = true;
        slab.userData = { buildingId: def.id };
        bGroup.add(slab);
        clickableMeshes.push(slab);

        // Corner columns
        const corners: [number, number][] = [
          [-fw / 2 + 0.1, -fd / 2 + 0.1],
          [fw / 2 - 0.1, -fd / 2 + 0.1],
          [-fw / 2 + 0.1, fd / 2 - 0.1],
          [fw / 2 - 0.1, fd / 2 - 0.1],
        ];
        corners.forEach(([cx, cz]) => {
          const col = new THREE.Mesh(new THREE.BoxGeometry(0.14, floorH, 0.14), colMat);
          col.position.set(cx, fy + floorH / 2, cz);
          bGroup.add(col);
        });

        // Back & side cutaway translucent glass walls (front left open for cutaway inspection!)
        const backGlass = new THREE.Mesh(new THREE.BoxGeometry(fw - 0.1, floorH - 0.12, 0.06), glassMat);
        backGlass.position.set(0, fy + floorH / 2, -fd / 2 + 0.05);
        bGroup.add(backGlass);

        const leftGlass = new THREE.Mesh(new THREE.BoxGeometry(0.06, floorH - 0.12, fd - 0.1), glassMat);
        leftGlass.position.set(-fw / 2 + 0.05, fy + floorH / 2, 0);
        bGroup.add(leftGlass);

        // Populate detailed recognizable interior on ground floor (and executive top floor for HQ)
        if (f === 0 || (def.id === 'hq' && f === floors - 1)) {
          populateArenaInterior(bGroup, def, fy + 0.12, accentHex);
        }
      }

      // Roof parapet + glowing architectural trim
      const roofY = floors * floorH;
      const roof = new THREE.Mesh(new THREE.BoxGeometry(fw + 0.12, 0.14, fd + 0.12), slabMat);
      roof.position.y = roofY + 0.07;
      roof.castShadow = true;
      roof.userData = { buildingId: def.id };
      bGroup.add(roof);
      clickableMeshes.push(roof);

      const trim = new THREE.Mesh(
        new THREE.BoxGeometry(fw + 0.18, 0.09, fd + 0.18),
        new THREE.MeshStandardMaterial({
          color: accentHex,
          emissive: accentHex,
          emissiveIntensity: selectedBuildingId === def.id ? 1.1 : 0.45,
        }),
      );
      trim.position.y = roofY + 0.17;
      bGroup.add(trim);

      // Live synchronized status indicators from PostgreSQL roomActivity
      const act = roomActivity[def.roomId];
      if (act?.crisis_active || def.id === 'crisis') {
        const beacon = new THREE.Mesh(
          new THREE.SphereGeometry(0.24, 12, 12),
          new THREE.MeshStandardMaterial({
            color: 0xff647c,
            emissive: 0xff647c,
            emissiveIntensity: act?.crisis_active ? 1.5 : 0.35,
          }),
        );
        beacon.position.set(0, roofY + 0.55, 0);
        bGroup.add(beacon);
        if (act?.crisis_active) alertBeacons.push(beacon);
      }

      if (act?.meeting_active || act?.open_assignments || act?.unread_messages) {
        const ringColor = act?.crisis_active
          ? 0xff647c
          : act?.meeting_active
            ? 0x38e8da
            : accentHex;
        const ring = new THREE.Mesh(
          new THREE.RingGeometry(Math.max(fw, fd) * 0.58, Math.max(fw, fd) * 0.67, 28),
          new THREE.MeshBasicMaterial({ color: ringColor, side: THREE.DoubleSide, transparent: true, opacity: 0.72 }),
        );
        ring.rotation.x = -Math.PI / 2;
        ring.position.y = 0.06;
        bGroup.add(ring);
        meetingRings.push(ring);
      }

      scene.add(bGroup);
    });

    // Raycaster for clicking any of the 11 buildings
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let pointerDownPos = { x: 0, y: 0 };

    const onPointerDown = (e: PointerEvent) => {
      pointerDownPos = { x: e.clientX, y: e.clientY };
    };

    const onPointerUp = (e: PointerEvent) => {
      const dist = Math.hypot(e.clientX - pointerDownPos.x, e.clientY - pointerDownPos.y);
      if (dist > 6) return; // Ignore orbit drags
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(clickableMeshes, false);
      const firstHit = hits[0];
      if (firstHit) {
        const bid = firstHit.object.userData?.buildingId as string | undefined;
        const found = ELEVEN_CAMPUS_ARENAS.find((b) => b.id === bid);
        if (found) onSelectRef.current(found);
      }
    };

    renderer.domElement.addEventListener('pointerdown', onPointerDown);
    renderer.domElement.addEventListener('pointerup', onPointerUp);

    const onResize = () => {
      if (!container) return;
      const w = container.clientWidth || 960;
      const nh = container.clientHeight || height;
      camera.aspect = w / nh;
      camera.updateProjectionMatrix();
      renderer.setSize(w, nh);
    };
    window.addEventListener('resize', onResize);

    // Animation loop + real FPS/draw-call/triangle measurement
    let rafId = 0;
    let frames = 0;
    let lastMeasure = performance.now();
    const clock = new THREE.Clock();

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const elapsed = clock.getElapsedTime();

      // Smooth camera transition toward focused building
      if (cameraTargetRef.current) {
        camera.position.lerp(cameraTargetRef.current.pos, 0.08);
        controls.target.lerp(cameraTargetRef.current.lookAt, 0.08);
        if (camera.position.distanceTo(cameraTargetRef.current.pos) < 0.15) {
          cameraTargetRef.current = null;
        }
      }

      alertBeacons.forEach((b) => {
        const s = 0.85 + Math.sin(elapsed * 6) * 0.3;
        b.scale.setScalar(s);
      });
      meetingRings.forEach((r, idx) => {
        const mat = r.material as THREE.MeshBasicMaterial;
        mat.opacity = 0.45 + Math.sin(elapsed * 3 + idx) * 0.28;
      });

      controls.update();
      renderer.render(scene, camera);

      frames++;
      const now = performance.now();
      if (now - lastMeasure >= 900) {
        const fps = Math.round((frames * 1000) / (now - lastMeasure));
        onTelemetryRef.current?.({
          fps,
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
      window.removeEventListener('resize', onResize);
      renderer.domElement.removeEventListener('pointerdown', onPointerDown);
      renderer.domElement.removeEventListener('pointerup', onPointerUp);
      controls.dispose();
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
  }, [webglOk, hqTier, hqTheme, dayMode, roomActivity, selectedBuildingId, height]);

  if (!webglOk) {
    return (
      <div className="flex h-[420px] items-center justify-center rounded-2xl border border-white/10 bg-[#071c20] p-6 text-center text-sm text-[#b7ccd1]">
        WebGL is unavailable in this browser context. Use the 11-building interactive campus directory below.
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      style={{ height: `${height}px` }}
      className="w-full cursor-grab overflow-hidden rounded-2xl active:cursor-grabbing"
    />
  );
}
