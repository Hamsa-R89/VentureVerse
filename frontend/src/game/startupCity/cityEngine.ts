import type { WorldBuildingState } from '../../api/game';

export interface CityCollider {
  id: string;
  minX: number;
  maxX: number;
  minZ: number;
  maxZ: number;
  centerX: number;
  centerZ: number;
  interactRadius: number;
}

export interface CityPlayerState {
  x: number;
  y: number;
  z: number;
  vy: number;
  facingYaw: number;
  cameraYaw: number;
  isMoving: boolean;
  isSprinting: boolean;
  nearbyBuildingId: string | null;
}

export const CITY_BOUND = 34;
export const WALK_SPEED = 7.5;
export const SPRINT_SPEED = 13.0;
export const CITY_JUMP_VELOCITY = 9.5;
export const CITY_GRAVITY = -25.0;
export const PLAYER_RADIUS = 0.65;

export function buildCityColliders(buildings: WorldBuildingState[]): CityCollider[] {
  return buildings.map((b) => {
    const cx = b.position[0] ?? 0;
    const cz = b.position[2] ?? 0;
    const halfW = b.id === 'hq' ? 2.8 : 2.3;
    const halfD = b.id === 'hq' ? 2.8 : 2.3;
    return {
      id: b.id,
      minX: cx - halfW,
      maxX: cx + halfW,
      minZ: cz - halfD,
      maxZ: cz + halfD,
      centerX: cx,
      centerZ: cz,
      interactRadius: b.id === 'hq' ? 5.6 : 4.9,
    };
  });
}

export class StartupCityController {
  player: CityPlayerState;
  colliders: CityCollider[];

  constructor(buildings: WorldBuildingState[]) {
    this.colliders = buildCityColliders(buildings);
    // Spawn on the central avenue just south of HQ
    this.player = {
      x: 0,
      y: 0,
      z: 6.8,
      vy: 0,
      facingYaw: Math.PI,
      cameraYaw: 0,
      isMoving: false,
      isSprinting: false,
      nearbyBuildingId: null,
    };
  }

  updateBuildings(buildings: WorldBuildingState[]): void {
    this.colliders = buildCityColliders(buildings);
  }

  jump(): boolean {
    if (this.player.y <= 0.02) {
      this.player.vy = CITY_JUMP_VELOCITY;
      return true;
    }
    return false;
  }

  private collidesAt(nx: number, nz: number): boolean {
    if (Math.abs(nx) > CITY_BOUND || Math.abs(nz) > CITY_BOUND) return true;
    for (const c of this.colliders) {
      if (
        nx + PLAYER_RADIUS > c.minX &&
        nx - PLAYER_RADIUS < c.maxX &&
        nz + PLAYER_RADIUS > c.minZ &&
        nz - PLAYER_RADIUS < c.maxZ
      ) {
        return true;
      }
    }
    return false;
  }

  step(
    rawDt: number,
    input: { forward: number; right: number; sprint: boolean },
  ): CityPlayerState {
    const dt = Math.min(0.05, Math.max(0, rawDt));
    const p = this.player;

    const len = Math.hypot(input.forward, input.right);
    p.isMoving = len > 0.05;
    p.isSprinting = p.isMoving && input.sprint;

    if (p.isMoving) {
      const nf = input.forward / len;
      const nr = input.right / len;
      const speed = p.isSprinting ? SPRINT_SPEED : WALK_SPEED;

      // Move relative to camera yaw (forward = -sin(yaw), -cos(yaw))
      const sinY = Math.sin(p.cameraYaw);
      const cosY = Math.cos(p.cameraYaw);
      const moveX = (-sinY * nf + cosY * nr) * speed * dt;
      const moveZ = (-cosY * nf - sinY * nr) * speed * dt;

      // Axis-separated AABB collision resolution for smooth wall sliding
      const tryX = p.x + moveX;
      if (!this.collidesAt(tryX, p.z)) {
        p.x = tryX;
      }
      const tryZ = p.z + moveZ;
      if (!this.collidesAt(p.x, tryZ)) {
        p.z = tryZ;
      }

      p.facingYaw = Math.atan2(moveX, moveZ);
    }

    // Jump & gravity
    if (p.y > 0 || p.vy > 0) {
      p.y += p.vy * dt;
      p.vy += CITY_GRAVITY * dt;
      if (p.y <= 0) {
        p.y = 0;
        p.vy = 0;
      }
    }

    // Nearest interactable building check
    let nearestId: string | null = null;
    let nearestDist = Infinity;
    for (const c of this.colliders) {
      const dist = Math.hypot(p.x - c.centerX, p.z - c.centerZ);
      if (dist <= c.interactRadius && dist < nearestDist) {
        nearestDist = dist;
        nearestId = c.id;
      }
    }
    p.nearbyBuildingId = nearestId;

    return p;
  }
}
