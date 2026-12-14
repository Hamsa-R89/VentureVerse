import { describe, expect, it } from 'vitest';
import { BASE_SPEED_MPS, StartupRushEngine } from '../game/startupRush/engine';

describe('Startup Rush 3D Endless-Runner Engine', () => {
  it('switches lanes within [-1, 0, 1] bounds only while playing', () => {
    const engine = new StartupRushEngine({ seed: 42 });
    engine.moveLeft(); // ignored while phase === 'ready'
    expect(engine.state.lane).toBe(0);

    engine.start();
    engine.moveLeft();
    expect(engine.state.lane).toBe(-1);
    engine.moveLeft();
    expect(engine.state.lane).toBe(-1);
    engine.moveRight();
    engine.moveRight();
    expect(engine.state.lane).toBe(1);
    engine.moveRight();
    expect(engine.state.lane).toBe(1);
  });

  it('jumps cleanly over low Cash-Burn Hurdle without losing a life', () => {
    const engine = new StartupRushEngine({ seed: 7 });
    engine.start();
    engine.state.spawnTimer = 99; // control entities manually
    engine.state.entities = [
      { id: 1, category: 'obstacle', kind: 'burn_barrier', lane: 0, z: -2.2, collectedOrHit: false },
    ];

    engine.jump();
    for (let i = 0; i < 12; i += 1) {
      engine.step(0.03);
    }

    expect(engine.state.lives).toBe(3);
    expect(engine.state.burnHits).toBe(0);
  });

  it('slides cleanly underneath overhead Compliance Gate without losing a life', () => {
    const engine = new StartupRushEngine({ seed: 9 });
    engine.start();
    engine.state.spawnTimer = 99;
    engine.state.entities = [
      { id: 2, category: 'obstacle', kind: 'compliance_gate', lane: 0, z: -1.2, collectedOrHit: false },
    ];

    engine.slide();
    for (let i = 0; i < 10; i += 1) {
      engine.step(0.03);
    }

    expect(engine.state.lives).toBe(3);
    expect(engine.state.complianceHits).toBe(0);
  });

  it('penalizes Competitor Wall collision, resets combo, and shield absorbs 1 hit', () => {
    const engine = new StartupRushEngine({ seed: 11 });
    engine.start();
    engine.state.spawnTimer = 99;
    engine.state.combo = 5;
    engine.state.hasShield = true;
    engine.state.entities = [
      { id: 3, category: 'obstacle', kind: 'competitor_wall', lane: 0, z: -0.4, collectedOrHit: false },
    ];

    engine.step(0.04);
    expect(engine.state.lives).toBe(3);
    expect(engine.state.hasShield).toBe(false);

    // Clear invulnerability and hit a second wall without shield
    engine.state.invulnerableTimer = 0;
    engine.state.entities = [
      { id: 4, category: 'obstacle', kind: 'competitor_wall', lane: 0, z: -0.4, collectedOrHit: false },
    ];
    engine.step(0.04);
    expect(engine.state.lives).toBe(2);
    expect(engine.state.combo).toBe(0);
    expect(engine.state.competitorHits).toBe(1);
  });

  it('collects customers & investors, ramps speed, and produces tailored learning feedback', () => {
    const engine = new StartupRushEngine({ seed: 101, startupName: 'CloudDesk AI', sessionId: 'sess-1' });
    engine.start();
    engine.state.spawnTimer = 99;
    engine.state.entities = [
      { id: 5, category: 'collectible', kind: 'customer', lane: 0, z: -0.2, collectedOrHit: false },
      { id: 6, category: 'collectible', kind: 'investor', lane: 0, z: -0.5, collectedOrHit: false },
    ];

    engine.step(0.04);
    expect(engine.state.customersCollected).toBe(1);
    expect(engine.state.investorsCollected).toBe(1);
    expect(engine.state.fundingRaisedInr).toBe(30000);
    expect(engine.state.score).toBeGreaterThan(300);

    // Advance time to confirm speed increases
    for (let i = 0; i < 40; i += 1) engine.step(0.05);
    expect(engine.state.speedMps).toBeGreaterThan(BASE_SPEED_MPS);

    const res = engine.buildResult();
    expect(res.startupName).toBe('CloudDesk AI');
    expect(res.sessionId).toBe('sess-1');
    expect(res.learningFeedback.length).toBeGreaterThan(0);
  });
});
