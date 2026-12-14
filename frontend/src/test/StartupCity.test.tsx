import { describe, expect, it } from 'vitest';
import type { WorldBuildingState } from '../api/game';
import {
  CITY_BOUND,
  PLAYER_RADIUS,
  StartupCityController,
} from '../game/startupCity/cityEngine';

const SAMPLE_BUILDINGS: WorldBuildingState[] = [
  {
    id: 'hq',
    name: 'Startup HQ',
    district: 'startup_city',
    department: 'Headquarters',
    description: 'Central HQ',
    unlocked: true,
    unlock_requirement: 'Always unlocked',
    route: '/dashboard',
    challenge_mode: 'startup_rush',
    color: '#8B7CFF',
    position: [0, 0, 0],
  },
  {
    id: 'marketing',
    name: 'Marketing Arena',
    district: 'retail_restaurant',
    department: 'Marketing',
    description: 'Campaigns',
    unlocked: true,
    unlock_requirement: 'Always unlocked',
    route: '/play/startup-rush',
    challenge_mode: 'customer_acquisition',
    color: '#37D6C0',
    position: [-14, 0, 6],
  },
];

describe('StartupCityController physics, collision & proximity', () => {
  it('moves character forward and faster while sprinting', () => {
    const walkCtrl = new StartupCityController(SAMPLE_BUILDINGS);
    const startZ = walkCtrl.player.z;
    for (let i = 0; i < 10; i++) {
      walkCtrl.step(0.05, { forward: -1, right: 0, sprint: false }); // move south away from HQ
    }
    const walkDist = walkCtrl.player.z - startZ;

    const sprintCtrl = new StartupCityController(SAMPLE_BUILDINGS);
    for (let i = 0; i < 10; i++) {
      sprintCtrl.step(0.05, { forward: -1, right: 0, sprint: true });
    }
    const sprintDist = sprintCtrl.player.z - startZ;

    expect(walkDist).toBeGreaterThan(2);
    expect(sprintDist).toBeGreaterThan(walkDist * 1.5);
  });

  it('jumps, prevents double-jump mid-air, and lands back at ground level', () => {
    const ctrl = new StartupCityController(SAMPLE_BUILDINGS);
    expect(ctrl.jump()).toBe(true);
    ctrl.step(0.05, { forward: 0, right: 0, sprint: false });
    expect(ctrl.player.y).toBeGreaterThan(0.2);
    expect(ctrl.jump()).toBe(false);

    for (let i = 0; i < 40; i++) {
      ctrl.step(0.05, { forward: 0, right: 0, sprint: false });
    }
    expect(ctrl.player.y).toBe(0);
    expect(ctrl.player.vy).toBe(0);
  });

  it('blocks walking inside building AABB and detects HQ proximity', () => {
    const ctrl = new StartupCityController(SAMPLE_BUILDINGS);
    // Walk north straight into HQ at (0, 0, 0) with half-depth 2.8
    for (let i = 0; i < 60; i++) {
      ctrl.step(0.05, { forward: 1, right: 0, sprint: true });
    }
    expect(ctrl.player.z).toBeGreaterThanOrEqual(2.8 + PLAYER_RADIUS - 0.1);
    expect(ctrl.player.nearbyBuildingId).toBe('hq');
  });

  it('clamps movement at the city perimeter boundary', () => {
    const ctrl = new StartupCityController(SAMPLE_BUILDINGS);
    for (let i = 0; i < 200; i++) {
      ctrl.step(0.05, { forward: 0, right: 1, sprint: true });
    }
    expect(ctrl.player.x).toBeLessThanOrEqual(CITY_BOUND);
    expect(ctrl.player.x).toBeGreaterThan(CITY_BOUND - 1.5);
  });
});
