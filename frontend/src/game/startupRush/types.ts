export type LaneIndex = -1 | 0 | 1;

export type RushPhase = 'ready' | 'playing' | 'paused' | 'finished';

export type CollectibleKind = 'customer' | 'investor' | 'shield';

export type ObstacleKind = 'burn_barrier' | 'compliance_gate' | 'competitor_wall';

export interface RushTrackEntity {
  id: number;
  category: 'collectible' | 'obstacle';
  kind: CollectibleKind | ObstacleKind;
  lane: LaneIndex;
  /** Distance ahead of the player (player is at z = 0; entities spawn at negative z and move toward +z). */
  z: number;
  collectedOrHit: boolean;
}

export interface RushObjectiveStatus {
  id: string;
  label: string;
  current: number;
  target: number;
  completed: boolean;
}

export interface RushHudSnapshot {
  phase: RushPhase;
  score: number;
  distanceMeters: number;
  speedMps: number;
  timeRemainingSec: number;
  lives: number;
  maxLives: number;
  hasShield: boolean;
  combo: number;
  multiplier: number;
  customersCollected: number;
  investorsCollected: number;
  fundingRaisedInr: number;
  obstaclesDodged: number;
  obstaclesHit: number;
  lane: LaneIndex;
  isJumping: boolean;
  isSliding: boolean;
  bannerText: string | null;
  bannerTone: 'positive' | 'warning' | 'critical' | null;
  objectives: RushObjectiveStatus[];
}

export interface RushRunResult {
  score: number;
  distanceMeters: number;
  survivedFullSprint: boolean;
  timeElapsedSec: number;
  customersCollected: number;
  investorsCollected: number;
  fundingRaisedInr: number;
  obstaclesHit: number;
  burnHits: number;
  complianceHits: number;
  competitorHits: number;
  maxCombo: number;
  objectivesCompleted: number;
  totalObjectives: number;
  achievements: string[];
  eventsTriggered: string[];
  learningFeedback: string[];
  sessionId: string | null;
  startupName: string;
  completedAt: string;
}

export interface PersistedStartupRushStats {
  high_score: number;
  runs_played: number;
  total_customers_collected: number;
  total_funding_raised_inr: number;
  achievements: string[];
  recent_runs: Array<{
    score: number;
    customers: number;
    funding_inr: number;
    survived: boolean;
    session_id: string | null;
    startup_name: string;
    completed_at: string;
  }>;
}
