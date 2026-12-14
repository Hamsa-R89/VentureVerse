import type { CompanyEmployee } from '../../api/company';

export type FounderPosture = 'standing' | 'walking' | 'running' | 'sitting' | 'typing' | 'talking';
export type HQFloorIndex = 0 | 1 | 2;

export const HQ_FLOOR_LABELS: Record<HQFloorIndex, { name: string; subtitle: string }> = {
  0: { name: 'Ground Floor', subtitle: 'Reception, Marketing, Sales, Support, Operations & Cafeteria' },
  1: { name: 'First Floor', subtitle: 'CEO Office, Secretary, Finance, HR & Product/Tech Lab' },
  2: { name: 'Second Floor', subtitle: 'Executive Boardroom, Crisis Room, Decision Arena, Investor & Mentoring' },
};

export interface HQRoomZone {
  id: string;
  floor: HQFloorIndex;
  label: string;
  department: string;
  side: 'north' | 'south' | 'center';
  center: [number, number]; // x, z
  size: [number, number]; // width, depth
  doorX: number; // x coordinate of the open doorway on corridor-facing wall
  floorStyle: 'wood' | 'marble' | 'carpet';
  accent: string;
  workstationPos: [number, number];
  arenaRouteSuffix?: string;
}

export interface HQBoxCollider {
  id: string;
  floor: HQFloorIndex;
  minX: number;
  maxX: number;
  minZ: number;
  maxZ: number;
  kind: 'wall' | 'desk';
  roomId?: string;
  seatX?: number;
  seatZ?: number;
  seatYaw?: number;
}

export interface HQPlayerState {
  floor: HQFloorIndex;
  x: number;
  y: number;
  z: number;
  vy: number;
  facingYaw: number;
  cameraYaw: number;
  posture: FounderPosture;
  seatedDeskId: string | null;
  currentRoomId: string;
  nearbyEmployeeId: string | null;
  nearbyDeskId: string | null;
}

/**
 * 3-Floor Connected Corporate Headquarters Architecture:
 * Every floor has a bright central marble corridor (z from -2.8 to +2.8, x from -18 to +18)
 * flanked by enclosed, glass-fronted north cabins (z = -7.5) and south cabins (z = +7.5)
 * with real walls and 2.4m-wide walkable doorways!
 */
export const HQ_ROOMS: HQRoomZone[] = [
  // ================= GROUND FLOOR (0) — COMPANY OPERATIONS =================
  {
    id: 'reception',
    floor: 0,
    label: 'Reception & Visitor Lobby',
    department: 'Executive',
    side: 'south',
    center: [0, 7.5],
    size: [11.6, 9.0],
    doorX: 0,
    floorStyle: 'marble',
    accent: '#c89d6c',
    workstationPos: [0, 8.2],
  },
  {
    id: 'marketing',
    floor: 0,
    label: 'Marketing Studio',
    department: 'Marketing',
    side: 'north',
    center: [-12, -7.5],
    size: [11.6, 9.0],
    doorX: -12,
    floorStyle: 'wood',
    accent: '#0d9488',
    workstationPos: [-12, -9.2],
    arenaRouteSuffix: 'marketing-arena',
  },
  {
    id: 'sales',
    floor: 0,
    label: 'Sales & CRM Office',
    department: 'Sales',
    side: 'north',
    center: [0, -7.5],
    size: [11.6, 9.0],
    doorX: 0,
    floorStyle: 'carpet',
    accent: '#d97706',
    workstationPos: [0, -9.2],
    arenaRouteSuffix: 'decision-arena',
  },
  {
    id: 'support',
    floor: 0,
    label: 'Customer Support Center',
    department: 'Support',
    side: 'north',
    center: [12, -7.5],
    size: [11.6, 9.0],
    doorX: 12,
    floorStyle: 'carpet',
    accent: '#2563eb',
    workstationPos: [12, -9.2],
  },
  {
    id: 'operations',
    floor: 0,
    label: 'Operations & Logistics',
    department: 'Operations',
    side: 'south',
    center: [-12, 7.5],
    size: [11.6, 9.0],
    doorX: -12,
    floorStyle: 'carpet',
    accent: '#ea580c',
    workstationPos: [-12, 9.0],
    arenaRouteSuffix: 'decision-arena',
  },
  {
    id: 'cafeteria',
    floor: 0,
    label: 'Cafeteria & Collaboration Lounge',
    department: 'Culture',
    side: 'south',
    center: [12, 7.5],
    size: [11.6, 9.0],
    doorX: 12,
    floorStyle: 'wood',
    accent: '#b45309',
    workstationPos: [12, 9.2],
  },

  // ================= FIRST FLOOR (1) — MANAGEMENT & ADMINISTRATION =================
  {
    id: 'hq',
    floor: 1,
    label: 'Private CEO Office',
    department: 'Executive',
    side: 'north',
    center: [-12, -7.5],
    size: [11.6, 9.0],
    doorX: -12,
    floorStyle: 'wood',
    accent: '#8b5cf6',
    workstationPos: [-12, -9.0],
    arenaRouteSuffix: 'hub',
  },
  {
    id: 'secretary',
    floor: 1,
    label: 'Secretary & Executive Desk',
    department: 'Executive',
    side: 'north',
    center: [0, -7.5],
    size: [11.6, 9.0],
    doorX: 0,
    floorStyle: 'marble',
    accent: '#6366f1',
    workstationPos: [0, -8.5],
  },
  {
    id: 'finance',
    floor: 1,
    label: 'Finance Department',
    department: 'Finance',
    side: 'north',
    center: [12, -7.5],
    size: [11.6, 9.0],
    doorX: 12,
    floorStyle: 'wood',
    accent: '#059669',
    workstationPos: [12, -9.2],
    arenaRouteSuffix: 'finance',
  },
  {
    id: 'hr',
    floor: 1,
    label: 'Human Resources Cabin',
    department: 'HR',
    side: 'south',
    center: [-12, 7.5],
    size: [11.6, 9.0],
    doorX: -12,
    floorStyle: 'wood',
    accent: '#db2777',
    workstationPos: [-12, 9.0],
  },
  {
    id: 'technology',
    floor: 1,
    label: 'Product & Technology Lab',
    department: 'Product',
    side: 'south',
    center: [0, 7.5],
    size: [11.6, 9.0],
    doorX: 0,
    floorStyle: 'carpet',
    accent: '#0284c7',
    workstationPos: [0, 9.0],
    arenaRouteSuffix: 'decision-arena',
  },
  {
    id: 'meeting_room',
    floor: 1,
    label: 'Employee Meeting Room',
    department: 'Operations',
    side: 'south',
    center: [12, 7.5],
    size: [11.6, 9.0],
    doorX: 12,
    floorStyle: 'carpet',
    accent: '#4f46e5',
    workstationPos: [12, 9.0],
  },

  // ================= SECOND FLOOR (2) — LEADERSHIP & STRATEGY =================
  {
    id: 'boardroom',
    floor: 2,
    label: 'Executive Boardroom',
    department: 'Boardroom',
    side: 'north',
    center: [-12, -7.5],
    size: [11.6, 9.0],
    doorX: -12,
    floorStyle: 'wood',
    accent: '#ca8a04',
    workstationPos: [-12, -9.8],
    arenaRouteSuffix: 'boardroom-crisis',
  },
  {
    id: 'crisis',
    floor: 2,
    label: 'Crisis Command Centre',
    department: 'Crisis',
    side: 'north',
    center: [0, -7.5],
    size: [11.6, 9.0],
    doorX: 0,
    floorStyle: 'carpet',
    accent: '#e11d48',
    workstationPos: [0, -9.2],
    arenaRouteSuffix: 'boardroom-crisis',
  },
  {
    id: 'decision_arena',
    floor: 2,
    label: 'Decision Arena & Strategy Room',
    department: 'Operations',
    side: 'north',
    center: [12, -7.5],
    size: [11.6, 9.0],
    doorX: 12,
    floorStyle: 'wood',
    accent: '#ea580c',
    workstationPos: [12, -9.2],
    arenaRouteSuffix: 'decision-arena',
  },
  {
    id: 'investor_room',
    floor: 2,
    label: 'Investor Meeting Suite',
    department: 'Boardroom',
    side: 'south',
    center: [-12, 7.5],
    size: [11.6, 9.0],
    doorX: -12,
    floorStyle: 'wood',
    accent: '#b45309',
    workstationPos: [-12, 9.2],
    arenaRouteSuffix: 'boardroom-crisis',
  },
  {
    id: 'learning',
    floor: 2,
    label: 'Learning & Mentoring Centre',
    department: 'Learning',
    side: 'south',
    center: [6, 7.5],
    size: [23.6, 9.0],
    doorX: 6,
    floorStyle: 'wood',
    accent: '#7c3aed',
    workstationPos: [6, 9.2],
    arenaRouteSuffix: 'mentor',
  },
];

export const HQ_BOUND_X = 17.5;
export const HQ_BOUND_Z = 11.4;
export const HQ_WALK_SPEED = 6.2;
export const HQ_SPRINT_SPEED = 10.4;
export const HQ_JUMP_VELOCITY = 8.4;
export const HQ_GRAVITY = -24.0;
export const HQ_PLAYER_RADIUS = 0.45;
export const DOOR_HALF_WIDTH = 1.35;

export function getRoomById(roomId: string): HQRoomZone {
  return HQ_ROOMS.find((r) => r.id === roomId) ?? HQ_ROOMS[0]!;
}

export function getEmployeeRoomAndPos(
  emp: CompanyEmployee,
  indexInRoom: number,
): { floor: HQFloorIndex; x: number; z: number; roomId: string } {
  const mappedId = emp.role_key === 'ceo_advisor' ? 'secretary' : emp.room_id;
  const room = HQ_ROOMS.find((r) => r.id === mappedId) ?? HQ_ROOMS[0]!;
  const offsetX = ((indexInRoom % 3) - 1) * 2.2;
  const zDir = room.side === 'north' ? -1 : 1;
  const ex = room.center[0] + offsetX + (indexInRoom === 0 ? 1.5 : 0);
  const ez = room.center[1] + zDir * 0.4;
  return { floor: room.floor, x: ex, z: ez, roomId: room.id };
}

export function buildFloorColliders(): HQBoxCollider[] {
  const colliders: HQBoxCollider[] = [];
  const wallT = 0.22;

  for (const r of HQ_ROOMS) {
    const [cx, cz] = r.center;
    const [rw, rd] = r.size;
    const minX = cx - rw / 2;
    const maxX = cx + rw / 2;
    const minZ = cz - rd / 2;
    const maxZ = cz + rd / 2;

    // Left and right solid dividing walls between cabins
    colliders.push({
      id: `wall_l_${r.id}`,
      floor: r.floor,
      minX: minX - wallT / 2,
      maxX: minX + wallT / 2,
      minZ,
      maxZ,
      kind: 'wall',
    });
    colliders.push({
      id: `wall_r_${r.id}`,
      floor: r.floor,
      minX: maxX - wallT / 2,
      maxX: maxX + wallT / 2,
      minZ,
      maxZ,
      kind: 'wall',
    });

    // Corridor-facing glass partition wall WITH walkable open doorway centered at doorX
    const frontZ = r.side === 'north' ? maxZ : minZ;
    const doorLeft = r.doorX - DOOR_HALF_WIDTH;
    const doorRight = r.doorX + DOOR_HALF_WIDTH;
    if (doorLeft > minX + 0.2) {
      colliders.push({
        id: `wall_fl_${r.id}`,
        floor: r.floor,
        minX,
        maxX: doorLeft,
        minZ: frontZ - wallT / 2,
        maxZ: frontZ + wallT / 2,
        kind: 'wall',
      });
    }
    if (doorRight < maxX - 0.2) {
      colliders.push({
        id: `wall_fr_${r.id}`,
        floor: r.floor,
        minX: doorRight,
        maxX,
        minZ: frontZ - wallT / 2,
        maxZ: frontZ + wallT / 2,
        kind: 'wall',
      });
    }

    // Main workstation desk inside the room
    const [wx, wz] = r.workstationPos;
    const seatOffset = r.side === 'north' ? 1.25 : -1.25;
    colliders.push({
      id: `desk_${r.id}`,
      floor: r.floor,
      minX: wx - 1.05,
      maxX: wx + 1.05,
      minZ: wz - 0.55,
      maxZ: wz + 0.55,
      kind: 'desk',
      roomId: r.id,
      seatX: wx,
      seatZ: wz + seatOffset,
      seatYaw: r.side === 'north' ? Math.PI : 0,
    });
  }
  return colliders;
}

export class CompanyHQController {
  player: HQPlayerState;
  colliders: HQBoxCollider[];
  employeePositions: Array<{ id: string; floor: HQFloorIndex; x: number; z: number; roomId: string }> = [];

  constructor(employees: CompanyEmployee[]) {
    this.colliders = buildFloorColliders();
    this.updateEmployees(employees);

    // Spawn in Ground Floor Central Corridor facing Reception & Marketing/Sales doors
    this.player = {
      floor: 0,
      x: 0,
      y: 0,
      z: 0.6,
      vy: 0,
      facingYaw: 0,
      cameraYaw: 0,
      posture: 'standing',
      seatedDeskId: null,
      currentRoomId: 'reception',
      nearbyEmployeeId: null,
      nearbyDeskId: null,
    };
  }

  updateEmployees(employees: CompanyEmployee[]): void {
    const counts: Record<string, number> = {};
    this.employeePositions = employees.map((emp) => {
      const key = emp.role_key === 'ceo_advisor' ? 'secretary' : emp.room_id;
      const idx = counts[key] ?? 0;
      counts[key] = idx + 1;
      const pos = getEmployeeRoomAndPos(emp, idx);
      return { id: emp.id, ...pos };
    });
  }

  switchFloor(floor: HQFloorIndex): void {
    this.player.floor = floor;
    this.player.seatedDeskId = null;
    this.player.posture = 'standing';
    this.player.x = 0;
    this.player.z = 0;
    this.player.y = 0;
    this.player.vy = 0;
    this.detectCurrentRoom();
  }

  teleportToRoom(roomId: string): void {
    const room = HQ_ROOMS.find((r) => r.id === roomId);
    if (!room) return;
    this.player.floor = room.floor;
    this.player.seatedDeskId = null;
    this.player.posture = 'standing';
    // Spawn cleanly inside the doorway of the target room
    this.player.x = room.doorX;
    this.player.z = room.side === 'north' ? room.center[1] + 2.2 : room.center[1] - 2.2;
    this.player.y = 0;
    this.player.vy = 0;
    this.player.facingYaw = room.side === 'north' ? Math.PI : 0;
    this.player.cameraYaw = room.side === 'north' ? 0 : Math.PI;
    this.player.currentRoomId = room.id;
  }

  toggleSit(): { seated: boolean; deskId: string | null; roomId: string } {
    if (this.player.seatedDeskId) {
      this.player.seatedDeskId = null;
      this.player.posture = 'standing';
      return { seated: false, deskId: null, roomId: this.player.currentRoomId };
    }
    const targetDesk =
      this.colliders.find(
        (c) => c.kind === 'desk' && c.floor === this.player.floor && c.id === this.player.nearbyDeskId,
      ) ??
      this.colliders.find(
        (c) => c.kind === 'desk' && c.floor === this.player.floor && c.roomId === this.player.currentRoomId,
      );
    if (!targetDesk || targetDesk.seatX === undefined || targetDesk.seatZ === undefined) {
      return { seated: false, deskId: null, roomId: this.player.currentRoomId };
    }
    this.player.x = targetDesk.seatX;
    this.player.z = targetDesk.seatZ;
    this.player.y = 0;
    this.player.vy = 0;
    this.player.facingYaw = targetDesk.seatYaw ?? Math.PI;
    this.player.seatedDeskId = targetDesk.id;
    this.player.posture = 'typing';
    this.player.currentRoomId = targetDesk.roomId ?? this.player.currentRoomId;
    return { seated: true, deskId: targetDesk.id, roomId: this.player.currentRoomId };
  }

  setTalking(active: boolean): void {
    if (this.player.seatedDeskId) return;
    this.player.posture = active ? 'talking' : 'standing';
  }

  jump(): boolean {
    if (this.player.seatedDeskId) this.player.seatedDeskId = null;
    if (this.player.y <= 0.02) {
      this.player.vy = HQ_JUMP_VELOCITY;
      return true;
    }
    return false;
  }

  private collidesAt(nx: number, nz: number): boolean {
    if (Math.abs(nx) > HQ_BOUND_X || Math.abs(nz) > HQ_BOUND_Z) return true;
    for (const c of this.colliders) {
      if (c.floor !== this.player.floor) continue;
      if (
        nx + HQ_PLAYER_RADIUS > c.minX &&
        nx - HQ_PLAYER_RADIUS < c.maxX &&
        nz + HQ_PLAYER_RADIUS > c.minZ &&
        nz - HQ_PLAYER_RADIUS < c.maxZ
      ) {
        return true;
      }
    }
    return false;
  }

  private detectCurrentRoom(): void {
    const p = this.player;
    const floorRooms = HQ_ROOMS.filter((r) => r.floor === p.floor);
    for (const r of floorRooms) {
      const halfW = r.size[0] / 2;
      const halfD = r.size[1] / 2;
      if (
        p.x >= r.center[0] - halfW &&
        p.x <= r.center[0] + halfW &&
        p.z >= r.center[1] - halfD &&
        p.z <= r.center[1] + halfD
      ) {
        p.currentRoomId = r.id;
        return;
      }
    }
    // In central corridor
    p.currentRoomId = floorRooms[0]?.id ?? 'reception';
  }

  step(
    rawDt: number,
    input: { forward: number; right: number; sprint: boolean },
  ): HQPlayerState {
    const dt = Math.min(0.05, Math.max(0, rawDt));
    const p = this.player;
    const len = Math.hypot(input.forward, input.right);

    if (len > 0.05) {
      p.seatedDeskId = null;
      const nf = input.forward / len;
      const nr = input.right / len;
      const speed = input.sprint ? HQ_SPRINT_SPEED : HQ_WALK_SPEED;
      const sinY = Math.sin(p.cameraYaw);
      const cosY = Math.cos(p.cameraYaw);
      const moveX = (-sinY * nf + cosY * nr) * speed * dt;
      const moveZ = (-cosY * nf - sinY * nr) * speed * dt;

      if (!this.collidesAt(p.x + moveX, p.z)) p.x += moveX;
      if (!this.collidesAt(p.x, p.z + moveZ)) p.z += moveZ;

      p.facingYaw = Math.atan2(moveX, moveZ);
      p.posture = input.sprint ? 'running' : 'walking';
    } else if (!p.seatedDeskId && p.posture !== 'talking') {
      p.posture = 'standing';
    }

    if (p.y > 0 || p.vy > 0) {
      p.y += p.vy * dt;
      p.vy += HQ_GRAVITY * dt;
      if (p.y <= 0) {
        p.y = 0;
        p.vy = 0;
      }
    }

    this.detectCurrentRoom();

    // Nearest desk on current floor
    let nearDesk: string | null = null;
    let nearDeskDist = 3.2;
    for (const c of this.colliders) {
      if (c.kind !== 'desk' || c.floor !== p.floor || c.seatX === undefined || c.seatZ === undefined) continue;
      const dist = Math.hypot(p.x - c.seatX, p.z - c.seatZ);
      if (dist < nearDeskDist) {
        nearDeskDist = dist;
        nearDesk = c.id;
      }
    }
    p.nearbyDeskId = nearDesk;

    // Nearest employee on current floor
    let nearEmp: string | null = null;
    let nearEmpDist = 3.8;
    for (const emp of this.employeePositions) {
      if (emp.floor !== p.floor) continue;
      const dist = Math.hypot(p.x - emp.x, p.z - emp.z);
      if (dist < nearEmpDist) {
        nearEmpDist = dist;
        nearEmp = emp.id;
      }
    }
    p.nearbyEmployeeId = nearEmp;

    return p;
  }
}
