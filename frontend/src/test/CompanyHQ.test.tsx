import { describe, expect, it } from 'vitest';
import type { CompanyEmployee } from '../api/company';
import { CompanyHQController } from '../game/companyHQ/hqEngine';

const SAMPLE_EMPLOYEES: CompanyEmployee[] = [
  {
    id: 'emp-fin',
    name: 'Rohan Deshmukh',
    role_key: 'finance_manager',
    role_title: 'Finance Manager',
    department: 'Finance',
    room_id: 'finance',
    responsibilities: 'Controls cash flow',
    work_status: 'waiting_for_founder',
    current_task: 'Auditing expenses',
    salary_inr: '68000.00',
    morale: 80,
    avatar_color: '#059669',
  },
];

describe('CompanyHQController 3-floor architecture, wall collision, sitting & employee proximity', () => {
  it('walks, sprints, jumps, and switches across all 3 corporate floors', () => {
    const ctrl = new CompanyHQController(SAMPLE_EMPLOYEES);
    expect(ctrl.player.floor).toBe(0);

    const startX = ctrl.player.x;
    ctrl.step(0.05, { forward: 0, right: 1, sprint: false });
    expect(ctrl.player.posture).toBe('walking');
    expect(ctrl.player.x).toBeGreaterThan(startX);

    ctrl.step(0.05, { forward: 0, right: 1, sprint: true });
    expect(ctrl.player.posture).toBe('running');

    expect(ctrl.jump()).toBe(true);
    ctrl.step(0.05, { forward: 0, right: 0, sprint: false });
    expect(ctrl.player.y).toBeGreaterThan(0.1);

    ctrl.switchFloor(2);
    expect(ctrl.player.floor).toBe(2);
  });

  it('blocks walking through solid office partition walls while allowing entry through open doorways', () => {
    const ctrl = new CompanyHQController(SAMPLE_EMPLOYEES);
    // Position in Ground Floor corridor at x = -8 (solid glass wall of Marketing Studio, doorway is at x = -12)
    ctrl.player.x = -8;
    ctrl.player.z = -1.5;
    for (let i = 0; i < 35; i++) {
      ctrl.step(0.05, { forward: 1, right: 0, sprint: false });
    }
    // Blocked by corridor glass wall at z = -3.0
    expect(ctrl.player.z).toBeGreaterThanOrEqual(-3.6);

    // Move to open doorway at x = -12 and walk smoothly inside Marketing Studio
    ctrl.player.x = -12;
    ctrl.player.z = -1.5;
    for (let i = 0; i < 35; i++) {
      ctrl.step(0.05, { forward: 1, right: 0, sprint: false });
    }
    expect(ctrl.player.z).toBeLessThan(-4.5);
    expect(ctrl.player.currentRoomId).toBe('marketing');
  });

  it('sits at workstation with typing posture and detects Finance Manager on Floor 1', () => {
    const ctrl = new CompanyHQController(SAMPLE_EMPLOYEES);
    ctrl.teleportToRoom('finance');
    expect(ctrl.player.floor).toBe(1);
    expect(ctrl.player.currentRoomId).toBe('finance');

    const res = ctrl.toggleSit();
    expect(res.seated).toBe(true);
    expect(ctrl.player.posture).toBe('typing');

    const stand = ctrl.toggleSit();
    expect(stand.seated).toBe(false);
    expect(ctrl.player.posture).toBe('standing');

    // Step north toward Finance Manager inside Finance Department
    for (let i = 0; i < 18; i++) {
      ctrl.step(0.05, { forward: 1, right: 0, sprint: false });
    }
    expect(ctrl.player.nearbyEmployeeId).toBe('emp-fin');
  });
});
