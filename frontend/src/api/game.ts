import { apiRequest } from './client';

export type ChallengeMode =
  | 'startup_rush'
  | 'customer_acquisition'
  | 'investor_funding'
  | 'cashflow_survival'
  | 'compliance_run'
  | 'competitor_avoidance'
  | 'business_crisis'
  | 'final_founder';

export type EnvironmentCode =
  | 'startup_city'
  | 'financial_district'
  | 'technology_park'
  | 'retail_restaurant'
  | 'investor_district'
  | 'corporate_district';

export type HQTheme = 'emerald' | 'cyan' | 'violet' | 'gold';

export interface WorldBuildingState {
  id: string;
  name: string;
  district: EnvironmentCode;
  department: string;
  description: string;
  unlocked: boolean;
  unlock_requirement: string;
  route: string;
  challenge_mode: ChallengeMode | null;
  color: string;
  position: [number, number, number];
}

export interface DailyChallengeInfo {
  date: string;
  challenge_mode: ChallengeMode;
  environment_code: EnvironmentCode;
  title: string;
  bonus_xp: number;
  completed_today: boolean;
}

export interface GameWorldState {
  level: number;
  level_title: string;
  xp: number;
  xp_for_next_level: number;
  hq_tier: number;
  hq_theme: HQTheme;
  unlocked_districts: EnvironmentCode[];
  unlocked_buildings: string[];
  achievements: string[];
  total_runs: number;
  best_score: number;
  total_customers_acquired: number;
  total_funding_raised_inr: string;
  active_session_id: string | null;
  active_startup_name: string;
  active_industry_code: string;
  active_cash_balance: string | null;
  active_turn_number: number | null;
  daily_challenge: DailyChallengeInfo;
  buildings: WorldBuildingState[];
}

export interface GameRunSubmitPayload {
  idempotency_key: string;
  challenge_mode: ChallengeMode;
  environment_code: EnvironmentCode;
  session_id?: string | null;
  score: number;
  distance_meters: number;
  customers_collected: number;
  investors_collected: number;
  funding_raised_inr: number;
  obstacles_hit: number;
  survived: boolean;
  objectives_completed: number;
  achievements_unlocked: string[];
  events_triggered: string[];
  learning_feedback: string[];
}

export interface GameRunRecord {
  id: string;
  challenge_mode: ChallengeMode;
  environment_code: EnvironmentCode;
  session_id: string | null;
  score: number;
  distance_meters: number;
  customers_collected: number;
  investors_collected: number;
  funding_raised_inr: string;
  obstacles_hit: number;
  survived: boolean;
  objectives_completed: number;
  xp_awarded: number;
  achievements_unlocked_json: string[];
  events_triggered_json: string[];
  learning_feedback_json: string[];
  created_at: string;
}

export interface GameRunSubmitResponse {
  run: GameRunRecord;
  xp_awarded: number;
  leveled_up: boolean;
  new_level: number;
  newly_unlocked_districts: string[];
  newly_unlocked_achievements: string[];
  recommended_simulation_action: {
    concept: string;
    explanation: string;
    action_label: string;
    route_suffix: string;
    target_route: string;
  };
  world_state: GameWorldState;
}

export interface LeaderboardEntry {
  rank: number;
  display_name: string;
  is_current_user: boolean;
  level: number;
  xp: number;
  best_score: number;
  total_runs: number;
}

export interface GameLeaderboardResponse {
  scope: string;
  entries: LeaderboardEntry[];
  note: string;
}

export const gameApi = {
  getWorldState: () => apiRequest<GameWorldState>('/game/world-state'),
  submitRun: (payload: GameRunSubmitPayload) =>
    apiRequest<GameRunSubmitResponse>('/game/runs', { method: 'POST', body: payload }),
  listRuns: (limit = 15) => apiRequest<GameRunRecord[]>(`/game/runs?limit=${limit}`),
  customizeHq: (payload: { hq_theme?: HQTheme; upgrade_hq_tier?: boolean }) =>
    apiRequest<GameWorldState>('/game/hq-customize', { method: 'PATCH', body: payload }),
  getLeaderboard: (scope: 'cohort' | 'personal' = 'cohort') =>
    apiRequest<GameLeaderboardResponse>(`/game/leaderboard?scope=${scope}`),
};
