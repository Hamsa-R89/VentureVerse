import type { ChallengeMode, EnvironmentCode } from '../../api/game';
import {
  CHALLENGE_MODES,
  RANDOM_BUSINESS_EVENTS,
  RUSH_ENVIRONMENTS,
  type RandomBusinessEvent,
} from './catalog';
import { soundEngine } from '../audio/soundEngine';
import type {
  CollectibleKind,
  LaneIndex,
  ObstacleKind,
  RushHudSnapshot,
  RushObjectiveStatus,
  RushPhase,
  RushRunResult,
  RushTrackEntity,
} from './types';

export const LANE_WIDTH = 2.4;
export const SPRINT_DURATION_SEC = 60;
export const BASE_SPEED_MPS = 12;
export const MAX_SPEED_MPS = 25;
export const JUMP_VELOCITY = 11.4;
export const GRAVITY = -28;
export const SLIDE_DURATION_SEC = 0.65;
export const SPAWN_Z = -68;
export const DESPAWN_Z = 9;
export const PLAYER_HIT_Z_MIN = -0.85;
export const PLAYER_HIT_Z_MAX = 0.85;

export function laneToX(lane: LaneIndex): number {
  return lane * LANE_WIDTH;
}

export interface StartupRushEngineState {
  phase: RushPhase;
  challengeMode: ChallengeMode;
  environmentCode: EnvironmentCode;
  durationSec: number;
  startupName: string;
  sessionId: string | null;
  lane: LaneIndex;
  playerX: number;
  playerY: number;
  velocityY: number;
  slideTimer: number;
  landingTimer: number;
  invulnerableTimer: number;
  shakeTimer: number;
  speedMps: number;
  distanceMeters: number;
  timeRemainingSec: number;
  score: number;
  lives: number;
  maxLives: number;
  hasShield: boolean;
  combo: number;
  maxCombo: number;
  customersCollected: number;
  investorsCollected: number;
  fundingRaisedInr: number;
  obstaclesDodged: number;
  obstaclesHit: number;
  burnHits: number;
  complianceHits: number;
  competitorHits: number;
  spawnTimer: number;
  eventTimer: number;
  activeEvent: RandomBusinessEvent | null;
  activeEventTimer: number;
  eventsTriggered: string[];
  nextEntityId: number;
  rngState: number;
  bannerText: string | null;
  bannerTone: 'positive' | 'warning' | 'critical' | null;
  bannerTimer: number;
  entities: RushTrackEntity[];
}

export class StartupRushEngine {
  state: StartupRushEngineState;

  constructor(options?: {
    startupName?: string;
    sessionId?: string | null;
    seed?: number;
    challengeMode?: ChallengeMode;
    environmentCode?: EnvironmentCode;
  }) {
    const mode = options?.challengeMode ?? 'startup_rush';
    const envCode = options?.environmentCode ?? CHALLENGE_MODES[mode].defaultEnvironment;
    this.state = this.createInitialState(
      options?.startupName || 'QuickBite Bengaluru',
      options?.sessionId ?? null,
      options?.seed ?? Date.now() % 2147483647,
      mode,
      envCode,
    );
  }

  private createInitialState(
    startupName: string,
    sessionId: string | null,
    seed: number,
    challengeMode: ChallengeMode,
    environmentCode: EnvironmentCode,
  ): StartupRushEngineState {
    const modeCfg = CHALLENGE_MODES[challengeMode];
    const envCfg = RUSH_ENVIRONMENTS[environmentCode];
    return {
      phase: 'ready',
      challengeMode,
      environmentCode,
      durationSec: modeCfg.durationSec,
      startupName,
      sessionId,
      lane: 0,
      playerX: 0,
      playerY: 0,
      velocityY: 0,
      slideTimer: 0,
      landingTimer: 0,
      invulnerableTimer: 0,
      shakeTimer: 0,
      speedMps: (BASE_SPEED_MPS + modeCfg.speedBonus) * envCfg.difficultyMultiplier,
      distanceMeters: 0,
      timeRemainingSec: modeCfg.durationSec,
      score: 0,
      lives: modeCfg.lives,
      maxLives: modeCfg.lives,
      hasShield: false,
      combo: 0,
      maxCombo: 0,
      customersCollected: 0,
      investorsCollected: 0,
      fundingRaisedInr: 0,
      obstaclesDodged: 0,
      obstaclesHit: 0,
      burnHits: 0,
      complianceHits: 0,
      competitorHits: 0,
      spawnTimer: 0.45,
      eventTimer: challengeMode === 'business_crisis' ? 9 : 14,
      activeEvent: null,
      activeEventTimer: 0,
      eventsTriggered: [],
      nextEntityId: 1,
      rngState: Math.max(1, Math.abs(seed | 0)),
      bannerText: null,
      bannerTone: null,
      bannerTimer: 0,
      entities: [],
    };
  }

  reset(
    startupName?: string,
    sessionId?: string | null,
    seed?: number,
    challengeMode?: ChallengeMode,
    environmentCode?: EnvironmentCode,
  ): void {
    const nextMode = challengeMode ?? this.state.challengeMode;
    const nextEnv = environmentCode ?? this.state.environmentCode;
    this.state = this.createInitialState(
      startupName ?? this.state.startupName,
      sessionId !== undefined ? sessionId : this.state.sessionId,
      seed ?? (Date.now() % 2147483647),
      nextMode,
      nextEnv,
    );
  }

  start(): void {
    if (this.state.phase === 'finished') {
      this.reset();
    }
    this.state.phase = 'playing';
    this.setBanner('Sprint started! Collect customers & dodge cash-burn obstacles.', 'positive', 2.2);
  }

  togglePause(): void {
    if (this.state.phase === 'playing') {
      this.state.phase = 'paused';
    } else if (this.state.phase === 'paused') {
      this.state.phase = 'playing';
    }
  }

  moveLeft(): void {
    if (this.state.phase !== 'playing') return;
    if (this.state.lane > -1) {
      this.state.lane = (this.state.lane - 1) as LaneIndex;
      soundEngine.play('lane');
    }
  }

  moveRight(): void {
    if (this.state.phase !== 'playing') return;
    if (this.state.lane < 1) {
      this.state.lane = (this.state.lane + 1) as LaneIndex;
      soundEngine.play('lane');
    }
  }

  jump(): void {
    if (this.state.phase !== 'playing') return;
    if (this.state.playerY <= 0.02) {
      this.state.velocityY = JUMP_VELOCITY;
      this.state.slideTimer = 0;
      soundEngine.play('jump');
    }
  }

  slide(): void {
    if (this.state.phase !== 'playing') return;
    if (this.state.playerY > 0.05) {
      // Fast-fall into a slide for responsive arcade feel
      this.state.velocityY = Math.min(this.state.velocityY, -14);
    }
    this.state.slideTimer = SLIDE_DURATION_SEC;
    soundEngine.play('slide');
  }

  private nextRand(): number {
    this.state.rngState = (this.state.rngState * 1664525 + 1013904223) % 4294967296;
    return this.state.rngState / 4294967296;
  }

  private setBanner(text: string, tone: 'positive' | 'warning' | 'critical', duration = 1.6): void {
    this.state.bannerText = text;
    this.state.bannerTone = tone;
    this.state.bannerTimer = duration;
  }

  getMultiplier(): number {
    const eventBonus = this.state.activeEvent?.bonusMultiplier ?? 0;
    return Math.min(5, 1 + Math.floor(this.state.combo / 4) + eventBonus);
  }

  private triggerRandomBusinessEvent(): void {
    const ev = RANDOM_BUSINESS_EVENTS[Math.floor(this.nextRand() * RANDOM_BUSINESS_EVENTS.length)]!;
    this.state.activeEvent = ev;
    this.state.activeEventTimer = 8.0;
    if (!this.state.eventsTriggered.includes(ev.code)) {
      this.state.eventsTriggered.push(ev.code);
    }
    this.setBanner(`EVENT: ${ev.title} — ${ev.description}`, ev.tone, 3.2);
    soundEngine.play('event');
  }

  private pickObstacleKind(): ObstacleKind {
    const modeBias = CHALLENGE_MODES[this.state.challengeMode].obstacleBias;
    const evCode = this.state.activeEvent?.code;
    const r = this.nextRand();
    if (evCode === 'unexpected_cost' || (modeBias === 'burn' && r < 0.65)) return 'burn_barrier';
    if (evCode === 'compliance_audit' || (modeBias === 'compliance' && r < 0.65)) return 'compliance_gate';
    if (evCode === 'competitor_price_war' || (modeBias === 'competitor' && r < 0.65)) return 'competitor_wall';
    return r < 0.36 ? 'burn_barrier' : r < 0.7 ? 'compliance_gate' : 'competitor_wall';
  }

  private pickCollectibleKind(): CollectibleKind {
    const modeBias = CHALLENGE_MODES[this.state.challengeMode].collectibleBias;
    const evCode = this.state.activeEvent?.code;
    const r = this.nextRand();
    if (evCode === 'investor_pitch_window' || (modeBias === 'investor' && r < 0.55)) return 'investor';
    if (evCode === 'demand_surge' || evCode === 'viral_marketing' || (modeBias === 'customer' && r < 0.85)) {
      return 'customer';
    }
    return r < 0.72 ? 'customer' : r < 0.92 ? 'investor' : 'shield';
  }

  private spawnWave(): void {
    const lanes: LaneIndex[] = [-1, 0, 1];
    // Pick 1 primary obstacle lane (always leave at least 1 safe navigable route!)
    const obsLaneIdx = Math.floor(this.nextRand() * 3);
    const obsLane = lanes[obsLaneIdx]!;
    const obsKind = this.pickObstacleKind();

    this.state.entities.push({
      id: this.state.nextEntityId++,
      category: 'obstacle',
      kind: obsKind,
      lane: obsLane,
      z: SPAWN_Z,
      collectedOrHit: false,
    });

    // At higher speeds, occasionally add a second obstacle in another lane (still leaving 1 open lane)
    if (this.state.speedMps > 16.5 && this.nextRand() < 0.42) {
      const otherLanes = lanes.filter((l) => l !== obsLane);
      const secondLane = otherLanes[Math.floor(this.nextRand() * otherLanes.length)]!;
      this.state.entities.push({
        id: this.state.nextEntityId++,
        category: 'obstacle',
        kind: this.nextRand() < 0.5 ? 'burn_barrier' : 'compliance_gate',
        lane: secondLane,
        z: SPAWN_Z,
        collectedOrHit: false,
      });
    }

    // Spawn 1–2 collectibles in an open lane
    const openLanes = lanes.filter((l) => l !== obsLane);
    const rewardLane = openLanes[Math.floor(this.nextRand() * openLanes.length)]!;
    const rewardKind = this.pickCollectibleKind();

    this.state.entities.push({
      id: this.state.nextEntityId++,
      category: 'collectible',
      kind: rewardKind,
      lane: rewardLane,
      z: SPAWN_Z - (rewardKind === 'customer' ? 2.5 : 0),
      collectedOrHit: false,
    });

    if (rewardKind === 'customer' && this.nextRand() < 0.55) {
      this.state.entities.push({
        id: this.state.nextEntityId++,
        category: 'collectible',
        kind: 'customer',
        lane: rewardLane,
        z: SPAWN_Z - 6.0,
        collectedOrHit: false,
      });
    }
  }

  step(rawDt: number): void {
    const dt = Math.min(0.05, Math.max(0, rawDt));
    const s = this.state;

    if (s.phase !== 'playing') return;

    // Timer & progressive difficulty ramp (scaled by challenge mode, environment & active event)
    const modeCfg = CHALLENGE_MODES[s.challengeMode];
    const envCfg = RUSH_ENVIRONMENTS[s.environmentCode];
    s.timeRemainingSec = Math.max(0, s.timeRemainingSec - dt);
    const progress = 1 - s.timeRemainingSec / Math.max(1, s.durationSec);
    const eventSpeed = s.activeEvent?.speedDelta ?? 0;
    s.speedMps =
      (BASE_SPEED_MPS + modeCfg.speedBonus + (MAX_SPEED_MPS - BASE_SPEED_MPS) * progress) *
        envCfg.difficultyMultiplier +
      eventSpeed;
    s.distanceMeters += s.speedMps * dt;
    s.score += Math.round(s.speedMps * dt * 2.2);

    // Controlled random business event scheduler
    if (s.activeEventTimer > 0) {
      s.activeEventTimer = Math.max(0, s.activeEventTimer - dt);
      if (s.activeEventTimer === 0) s.activeEvent = null;
    } else {
      s.eventTimer -= dt;
      if (s.eventTimer <= 0 && s.timeRemainingSec > 6) {
        this.triggerRandomBusinessEvent();
        s.eventTimer = s.challengeMode === 'business_crisis' ? 11 : 16;
      }
    }

    // Smooth lane X interpolation
    const targetX = laneToX(s.lane);
    s.playerX += (targetX - s.playerX) * Math.min(1, dt * 15);

    // Vertical jump physics + landing squash timer
    if (s.playerY > 0 || s.velocityY > 0) {
      const wasAirborne = s.playerY > 0.1;
      s.playerY += s.velocityY * dt;
      s.velocityY += GRAVITY * dt;
      if (s.playerY <= 0) {
        s.playerY = 0;
        s.velocityY = 0;
        if (wasAirborne) s.landingTimer = 0.14;
      }
    }

    if (s.landingTimer > 0) s.landingTimer = Math.max(0, s.landingTimer - dt);

    if (s.slideTimer > 0) s.slideTimer = Math.max(0, s.slideTimer - dt);
    if (s.invulnerableTimer > 0) s.invulnerableTimer = Math.max(0, s.invulnerableTimer - dt);
    if (s.shakeTimer > 0) s.shakeTimer = Math.max(0, s.shakeTimer - dt);
    if (s.bannerTimer > 0) {
      s.bannerTimer = Math.max(0, s.bannerTimer - dt);
      if (s.bannerTimer === 0) {
        s.bannerText = null;
        s.bannerTone = null;
      }
    }

    // Spawn waves faster as speed rises
    s.spawnTimer -= dt;
    if (s.spawnTimer <= 0) {
      this.spawnWave();
      s.spawnTimer = Math.max(0.58, 1.18 - progress * 0.52);
    }

    // Advance entities & evaluate collisions
    const isSliding = s.slideTimer > 0 && s.playerY < 0.2;
    const playerBottom = s.playerY;
    const playerTop = s.playerY + (isSliding ? 0.72 : 1.65);

    for (const ent of s.entities) {
      ent.z += s.speedMps * dt;

      if (ent.collectedOrHit) continue;

      const inZRange = ent.z >= PLAYER_HIT_Z_MIN && ent.z <= PLAYER_HIT_Z_MAX;
      const inSameLane = Math.abs(laneToX(ent.lane) - s.playerX) < 1.05;

      if (inZRange && inSameLane) {
        if (ent.category === 'collectible') {
          this.handleCollect(ent);
        } else {
          this.handleObstacleCollision(ent, playerBottom, playerTop);
        }
      }
    }

    // Prune passed entities & count cleanly dodged obstacles
    const remaining: RushTrackEntity[] = [];
    for (const ent of s.entities) {
      if (ent.z > DESPAWN_Z) {
        if (ent.category === 'obstacle' && !ent.collectedOrHit) {
          s.obstaclesDodged += 1;
        }
      } else {
        remaining.push(ent);
      }
    }
    s.entities = remaining;

    if (s.lives <= 0 || s.timeRemainingSec <= 0) {
      s.phase = 'finished';
    }
  }

  private handleCollect(ent: RushTrackEntity): void {
    const s = this.state;
    ent.collectedOrHit = true;
    s.combo += 1;
    s.maxCombo = Math.max(s.maxCombo, s.combo);
    const mult = this.getMultiplier();

    if (ent.kind === 'customer') {
      s.customersCollected += 1;
      s.fundingRaisedInr += 5000;
      s.score += 100 * mult;
      soundEngine.play('customer');
      this.setBanner(`+1 Customer Acquired! (+${100 * mult} pts · ${mult}x)`, 'positive', 1.0);
    } else if (ent.kind === 'investor') {
      s.investorsCollected += 1;
      s.fundingRaisedInr += 25000;
      s.score += 250 * mult;
      soundEngine.play('investor');
      this.setBanner(`Seed Investor Boost! +₹25,000 (+${250 * mult} pts)`, 'positive', 1.4);
    } else if (ent.kind === 'shield') {
      s.hasShield = true;
      s.score += 150;
      soundEngine.play('shield');
      this.setBanner('Cash Runway Shield Active! Next mistake absorbed.', 'positive', 1.6);
    }
  }

  private handleObstacleCollision(
    ent: RushTrackEntity,
    playerBottom: number,
    playerTop: number,
  ): void {
    const s = this.state;

    // Height clearance checks!
    if (ent.kind === 'burn_barrier' && playerBottom >= 0.85) {
      return; // Jumped cleanly over the low Cash-Burn hurdle!
    }
    if (ent.kind === 'compliance_gate' && playerTop <= 0.95) {
      return; // Slid cleanly underneath the overhead Compliance Gate!
    }

    ent.collectedOrHit = true;
    if (s.invulnerableTimer > 0) return;

    if (s.hasShield) {
      s.hasShield = false;
      s.invulnerableTimer = 0.8;
      this.setBanner('Runway Shield absorbed the hit! Keep sprinting!', 'warning', 1.5);
      return;
    }

    s.obstaclesHit += 1;
    s.combo = 0;
    s.lives = Math.max(0, s.lives - 1);
    s.invulnerableTimer = 1.0;
    s.shakeTimer = 0.35;
    soundEngine.play('hit');

    if (ent.kind === 'burn_barrier') {
      s.burnHits += 1;
      this.setBanner('Hit Cash-Burn Hurdle! Jump (W / Space) over low costs.', 'critical', 1.8);
    } else if (ent.kind === 'compliance_gate') {
      s.complianceHits += 1;
      this.setBanner('Hit Compliance Gate! Slide (S / Down) under overhead blockers.', 'critical', 1.8);
    } else {
      s.competitorHits += 1;
      this.setBanner('Hit Competitor Wall! Switch lanes (A / D) to pivot.', 'critical', 1.8);
    }
  }

  getObjectives(): RushObjectiveStatus[] {
    const s = this.state;
    const modeCfg = CHALLENGE_MODES[s.challengeMode];
    const elapsed = Math.round(s.durationSec - s.timeRemainingSec);
    return [
      {
        id: 'customers',
        label: `Acquire ${modeCfg.customerTarget} Customers`,
        current: s.customersCollected,
        target: modeCfg.customerTarget,
        completed: s.customersCollected >= modeCfg.customerTarget,
      },
      {
        id: 'funding',
        label: `Generate ₹${modeCfg.fundingTargetInr.toLocaleString('en-IN')} Value`,
        current: s.fundingRaisedInr,
        target: modeCfg.fundingTargetInr,
        completed: s.fundingRaisedInr >= modeCfg.fundingTargetInr,
      },
      {
        id: 'survive',
        label: `Survive ${s.durationSec}s Sprint`,
        current: elapsed,
        target: s.durationSec,
        completed: s.timeRemainingSec <= 0 && s.lives > 0,
      },
    ];
  }

  getHudSnapshot(): RushHudSnapshot {
    const s = this.state;
    return {
      phase: s.phase,
      score: s.score,
      distanceMeters: Math.round(s.distanceMeters),
      speedMps: Number(s.speedMps.toFixed(1)),
      timeRemainingSec: Math.ceil(s.timeRemainingSec),
      lives: s.lives,
      maxLives: s.maxLives,
      hasShield: s.hasShield,
      combo: s.combo,
      multiplier: this.getMultiplier(),
      customersCollected: s.customersCollected,
      investorsCollected: s.investorsCollected,
      fundingRaisedInr: s.fundingRaisedInr,
      obstaclesDodged: s.obstaclesDodged,
      obstaclesHit: s.obstaclesHit,
      lane: s.lane,
      isJumping: s.playerY > 0.05,
      isSliding: s.slideTimer > 0 && s.playerY < 0.2,
      bannerText: s.bannerText,
      bannerTone: s.bannerTone,
      objectives: this.getObjectives(),
    };
  }

  buildResult(): RushRunResult {
    const s = this.state;
    const objectives = this.getObjectives();
    const objectivesCompleted = objectives.filter((o) => o.completed).length;
    const survivedFullSprint = s.timeRemainingSec <= 0 && s.lives > 0;

    const achievements: string[] = [];
    if (s.customersCollected >= 10) achievements.push('Customer Magnet');
    if (s.fundingRaisedInr >= 75000) achievements.push('Capital Raiser');
    if (survivedFullSprint) achievements.push('Sprint Survivor');
    if (survivedFullSprint && s.obstaclesHit === 0) achievements.push('Flawless Founder');
    if (s.maxCombo >= 8) achievements.push('Momentum Builder');

    const learningFeedback: string[] = [];
    if (s.burnHits > 0) {
      learningFeedback.push(
        `You hit ${s.burnHits} Cash-Burn Hurdle(s): anticipating fixed vs. variable expenses early lets founders leap over burn spikes before runway shrinks.`,
      );
    }
    if (s.complianceHits > 0) {
      learningFeedback.push(
        `You hit ${s.complianceHits} Compliance Gate(s): staying agile under regulatory overhead keeps operations moving without penalties.`,
      );
    }
    if (s.competitorHits > 0) {
      learningFeedback.push(
        `You hit ${s.competitorHits} Competitor Wall(s): when a rival blocks your lane, rapid strategic pivoting preserves customer momentum.`,
      );
    }
    if (learningFeedback.length === 0) {
      learningFeedback.push(
        'Strong execution! You balanced customer acquisition, investor funding, and obstacle avoidance—now apply that same risk awareness in Decision Arena.',
      );
    }

    return {
      score: s.score,
      distanceMeters: Math.round(s.distanceMeters),
      survivedFullSprint,
      timeElapsedSec: Math.round(SPRINT_DURATION_SEC - s.timeRemainingSec),
      customersCollected: s.customersCollected,
      investorsCollected: s.investorsCollected,
      fundingRaisedInr: s.fundingRaisedInr,
      obstaclesHit: s.obstaclesHit,
      burnHits: s.burnHits,
      complianceHits: s.complianceHits,
      competitorHits: s.competitorHits,
      maxCombo: s.maxCombo,
      objectivesCompleted,
      totalObjectives: objectives.length,
      achievements,
      eventsTriggered: [...s.eventsTriggered],
      learningFeedback,
      sessionId: s.sessionId,
      startupName: s.startupName,
      completedAt: new Date().toISOString(),
    };
  }
}
