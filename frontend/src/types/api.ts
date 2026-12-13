/**
 * Strict TypeScript API contracts derived directly from VentureVerse FastAPI Pydantic v2 schemas.
 * Financial & decimal values are transmitted as strings or numbers by FastAPI; helpers parse safely.
 */

export type DecimalValue = string | number;

// ---------------------------------------------------------------------------
// Auth & Learner
// ---------------------------------------------------------------------------

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  is_verified: boolean;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface LearnerProfile {
  id: string;
  user_id: string;
  institution: string | null;
  academic_level: string | null;
  experience_level: 'beginner' | 'intermediate' | 'advanced';
  learning_goals: string | null;
  preferred_language: string;
  total_sessions_completed: number;
  highest_score: DecimalValue | null;
  metadata_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface LearnerMeResponse {
  account: AuthUser;
  profile: LearnerProfile;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: 'bearer';
  expires_in: number;
}

export interface RegisterResponse {
  user: AuthUser;
  profile: LearnerProfile;
  tokens: TokenResponse;
}

export interface LoginResponse {
  user: AuthUser;
  tokens: TokenResponse;
}

export interface LearnerProfileUpdatePayload {
  full_name?: string | null;
  institution?: string | null;
  academic_level?: string | null;
  experience_level?: 'beginner' | 'intermediate' | 'advanced' | null;
  learning_goals?: string | null;
  preferred_language?: string | null;
  metadata_json?: Record<string, unknown> | null;
}

// ---------------------------------------------------------------------------
// Scenarios, Journeys, Departments & Concept Graph
// ---------------------------------------------------------------------------

export interface LearningJourney {
  slug: 'connect_the_dots' | 'decision_arena' | 'theory_to_reality';
  title: string;
  tagline: string;
  description: string;
  recommended_for: string;
  primary_workspace_route: string;
  mission_codes: string[];
}

export interface Department {
  id: string;
  scenario_id: string;
  slug: string;
  name: string;
  description: string;
  responsibilities: string[];
  kpis_owned: string[];
  display_order: number;
}

export interface DepartmentRelationship {
  id: string;
  source_department_id: string;
  source_department_slug: string;
  target_department_id: string;
  target_department_slug: string;
  relationship_type: string;
  description: string;
}

export interface MissionSummary {
  id: string;
  code: string;
  title: string;
  description: string;
  mission_type: string;
  sequence_order: number;
  target_turn: number;
  objectives_json: Record<string, unknown>;
}

export interface ScenarioSummary {
  id: string;
  slug: string;
  title: string;
  subtitle: string | null;
  industry: string;
  city: string;
  currency_code: string;
  initial_capital: DecimalValue;
  total_turns: number;
  difficulty_level: string;
  is_active: boolean;
}

export interface ScenarioDetail extends ScenarioSummary {
  description: string;
  initial_state_config: Record<string, unknown>;
  departments: Department[];
  missions: MissionSummary[];
  created_at: string;
  updated_at: string;
}

export interface BusinessConcept {
  id: string;
  scenario_id: string | null;
  department_id: string | null;
  department_slug: string | null;
  slug: string;
  name: string;
  category: string;
  summary: string;
  detailed_explanation: string | null;
  formula_expression: string | null;
  difficulty_level: string;
}

export interface ConceptRelationship {
  id: string;
  source_concept_id: string;
  source_concept_slug: string;
  target_concept_id: string;
  target_concept_slug: string;
  relationship_type: string;
  strength: DecimalValue;
  explanation: string | null;
}

export interface ConceptGraphResponse {
  scenario_slug: string;
  departments: Department[];
  department_relationships: DepartmentRelationship[];
  concepts: BusinessConcept[];
  concept_relationships: ConceptRelationship[];
}

// ---------------------------------------------------------------------------
// Game Sessions, Business State, Decisions & Snapshots
// ---------------------------------------------------------------------------

export interface BusinessState {
  id: string;
  session_id: string;
  turn_number: number;
  cash_balance: DecimalValue;
  cumulative_revenue: DecimalValue;
  cumulative_expenses: DecimalValue;
  monthly_burn_rate: DecimalValue;
  active_customers: number;
  total_orders: number;
  average_order_value: DecimalValue;
  customer_acquisition_cost: DecimalValue;
  customer_retention_rate: DecimalValue;
  brand_reputation: DecimalValue;
  market_share: DecimalValue;
  operational_capacity: number;
  team_morale: DecimalValue;
  extra_metrics: Record<string, unknown>;
  updated_at: string;
}

export interface GameSessionSummary {
  id: string;
  user_id: string;
  scenario_id: string;
  scenario_slug: string | null;
  startup_id?: string | null;
  startup_name?: string | null;
  industry_code?: string | null;
  session_number: number;
  status: string;
  current_turn: number;
  started_at: string;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface GameSessionDetail extends GameSessionSummary {
  business_state: BusinessState | null;
}

export type DecisionType =
  | 'pricing'
  | 'marketing'
  | 'operations'
  | 'hiring'
  | 'funding'
  | 'crisis_response'
  | 'product'
  | 'strategy';

export interface DecisionSubmissionPayload {
  idempotency_key?: string;
  decision_type: DecisionType;
  summary: string;
  rationale?: string;
  marketing_spend: number;
  delivery_capacity_investment: number;
  team_investment: number;
  tech_investment: number;
  price_per_order: number;
  discount_percent: number;
}

export interface StudentDecision {
  id: string;
  session_id: string;
  user_id: string;
  turn_number: number;
  idempotency_key: string | null;
  decision_type: string;
  summary: string;
  rationale: string | null;
  financial_impact: DecimalValue;
  decision_payload: Record<string, unknown>;
  outcome_payload: Record<string, unknown>;
  created_at: string;
}

export interface MetricSnapshot {
  id: string;
  session_id: string;
  turn_number: number;
  cash_balance: DecimalValue;
  period_revenue: DecimalValue;
  period_expenses: DecimalValue;
  net_profit: DecimalValue;
  active_customers: number;
  orders_fulfilled: number;
  customer_acquisition_cost: DecimalValue;
  customer_retention_rate: DecimalValue;
  brand_reputation: DecimalValue;
  market_share: DecimalValue;
  metrics_payload: Record<string, unknown>;
  created_at: string;
}

export interface DecisionExecutionResponse {
  session_id: string;
  status: string;
  executed_turn: number;
  next_turn: number;
  decision: StudentDecision;
  business_state: BusinessState;
  snapshot: MetricSnapshot;
}

// ---------------------------------------------------------------------------
// Marketing Arena
// ---------------------------------------------------------------------------

export interface MarketingAudience {
  id: string;
  slug: string;
  name: string;
  description: string;
  estimated_market_size: number;
  avg_order_value: DecimalValue;
  orders_per_customer: DecimalValue;
  response_multiplier: DecimalValue;
  channel_affinities: Record<string, unknown>;
}

export interface MarketingChannel {
  id: string;
  slug: string;
  name: string;
  description: string;
  cpm_inr: DecimalValue;
  base_ctr_percent: DecimalValue;
  base_conversion_rate_percent: DecimalValue;
  reach_ratio: DecimalValue;
  min_allocation_inr: DecimalValue;
  max_allocation_inr: DecimalValue;
}

export interface ChannelAllocationInput {
  channel: string;
  allocated_amount: number;
}

export type CampaignObjective =
  | 'awareness'
  | 'acquisition'
  | 'retention'
  | 'reactivation'
  | 'crisis_recovery';

export interface ChannelEstimatePreview {
  channel: string;
  channel_name: string;
  allocated_amount: DecimalValue;
  allocation_percentage: DecimalValue;
  affinity_multiplier: DecimalValue;
  estimated_impressions: number;
  estimated_reach: number;
  estimated_clicks: number;
  estimated_conversion_rate_percent: DecimalValue;
  estimated_conversions: number;
  estimated_cac: DecimalValue | null;
  estimated_demand_orders: number;
}

export interface BudgetValidationResponse {
  is_valid: boolean;
  currency_code: string;
  max_campaign_budget: DecimalValue;
  total_budget: DecimalValue;
  total_allocated: DecimalValue;
  remaining_budget: DecimalValue;
  available_business_cash: DecimalValue;
  errors: string[];
  estimated_summary: Record<string, unknown> | null;
  channel_estimates: ChannelEstimatePreview[];
}

export interface CampaignAllocation {
  id: string;
  campaign_id: string;
  channel: string;
  allocated_amount: DecimalValue;
  allocation_percentage: DecimalValue;
  estimated_impressions: number;
  estimated_reach: number;
  estimated_clicks: number;
  estimated_conversions: number;
  actual_impressions: number;
  actual_clicks: number;
  actual_conversions: number;
  conversion_rate_percent: DecimalValue;
  actual_cac: DecimalValue | null;
  actual_revenue: DecimalValue;
  actual_roi: DecimalValue | null;
}

export interface CampaignExecutionResult {
  id: string;
  campaign_id: string;
  session_id: string;
  user_id: string;
  executed_turn: number;
  total_spent: DecimalValue;
  total_impressions: number;
  total_reach: number;
  total_clicks: number;
  blended_conversion_rate: DecimalValue;
  customers_acquired: number;
  blended_cac: DecimalValue;
  demand_generated: number;
  orders_fulfilled: number;
  unfulfilled_orders: number;
  attributable_revenue: DecimalValue;
  marketing_roi: DecimalValue;
  cash_before: DecimalValue;
  cash_after: DecimalValue;
  satisfaction_before: DecimalValue;
  satisfaction_after: DecimalValue;
  capacity_constrained: boolean;
  insights_json: Record<string, unknown>;
  created_at: string;
}

export interface CampaignDetail {
  id: string;
  session_id: string;
  user_id: string | null;
  name: string;
  objective: string;
  target_segment: string;
  currency_code: string;
  total_budget: DecimalValue;
  total_allocated: DecimalValue;
  remaining_budget: DecimalValue;
  spent_budget: DecimalValue;
  start_turn: number;
  end_turn: number | null;
  status: string;
  launched_at: string | null;
  decision_id: string | null;
  allocations: CampaignAllocation[];
  execution_result: CampaignExecutionResult | null;
  created_at: string;
  updated_at: string;
}

export interface CampaignLaunchResponse {
  campaign: CampaignDetail;
  performance: CampaignExecutionResult;
  channels: CampaignAllocation[];
  business_state: BusinessState;
  snapshot: MetricSnapshot;
}

// ---------------------------------------------------------------------------
// Boardroom Crisis
// ---------------------------------------------------------------------------

export interface StakeholderPerspective {
  id: string;
  crisis_event_id: string | null;
  turn_number: number;
  stakeholder_role: string;
  stakeholder_name: string;
  title: string;
  content: string;
  sentiment: string;
  is_read: boolean;
  created_at: string;
}

export interface CrisisResponseOption {
  id: string;
  crisis_event_id: string;
  option_code: string;
  title: string;
  description: string;
  strategy_type: string;
  estimated_cost: DecimalValue;
  expected_effects: Record<string, unknown>;
  risk_level: string;
  resolution_outcome: string;
}

export interface BoardroomReport {
  id: string;
  crisis_event_id: string;
  session_id: string;
  turn_number: number;
  headline: string;
  crisis_summary: string;
  triggering_conditions: Record<string, unknown>;
  financial_metrics: Record<string, unknown>;
  operational_metrics: Record<string, unknown>;
  customer_impact: Record<string, unknown>;
  department_impact: Record<string, unknown>;
  contributing_decisions: Record<string, unknown>[];
  business_risks: string[];
  response_options: CrisisResponseOption[];
  created_at: string;
}

export interface CrisisResponseRecord {
  id: string;
  crisis_event_id: string;
  response_option_id: string;
  session_id: string;
  user_id: string;
  decision_id: string | null;
  executed_turn: number;
  reasoning: string;
  cost_incurred: DecimalValue;
  outcome_status: string;
  state_before: Record<string, unknown>;
  state_after: Record<string, unknown>;
  consequences_json: Record<string, unknown>;
  created_at: string;
}

export interface CrisisEventSummary {
  id: string;
  session_id: string;
  crisis_code: string;
  category: string | null;
  title: string;
  description: string;
  severity: string;
  triggered_turn: number;
  resolved_turn: number | null;
  status: string;
  trigger_metrics: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface CrisisDetail extends CrisisEventSummary {
  boardroom_report: BoardroomReport | null;
  stakeholder_perspectives: StakeholderPerspective[];
  response_options: CrisisResponseOption[];
  crisis_response: CrisisResponseRecord | null;
}

export interface CrisisDetectionResponse {
  session_id: string;
  evaluated_turn: number;
  newly_triggered_count: number;
  active_crises_count: number;
  newly_triggered: CrisisEventSummary[];
  active_crises: CrisisEventSummary[];
}

export interface CrisisResponseExecutionResponse {
  crisis: CrisisEventSummary;
  response: CrisisResponseRecord;
  business_state: BusinessState;
}

// ---------------------------------------------------------------------------
// AI Agents (Concept Connector, Business Mentor, Learning Evaluator)
// ---------------------------------------------------------------------------

export interface AgentMetadata {
  interaction_id: string;
  agent_type: string;
  interaction_type: string;
  provider_model: string | null;
  tokens_used: number | null;
  latency_ms: number | null;
  status: string;
  created_at: string;
}

export interface ConceptConnectorFeedback {
  is_connection_accurate: boolean;
  accuracy_assessment: string;
  relationship_explanation: string;
  missing_or_weak_links: string[];
  improvement_suggestions: string[];
  referenced_concept_slugs: string[];
}

export interface ConceptConnectionResponse {
  session_id: string;
  source_concept_slug: string;
  target_concept_slug: string;
  feedback: ConceptConnectorFeedback;
  metadata: AgentMetadata;
}

export interface BusinessMentorGuidance {
  socratic_guidance: string;
  tradeoffs_highlighted: string[];
  follow_up_questions: string[];
  hints: string[];
  cited_actual_metrics: Record<string, string>;
  educational_assumptions: string[];
}

export interface BusinessMentorResponse {
  session_id: string;
  turn_number: number;
  guidance: BusinessMentorGuidance;
  metadata: AgentMetadata;
}

export interface LearningEvaluationRecord {
  id: string;
  session_id: string;
  user_id: string;
  decision_id: string | null;
  concept_id: string | null;
  reflection_id: string | null;
  supersedes_evaluation_id: string | null;
  evaluation_version: number;
  is_latest: boolean;
  evaluation_scope: string;
  score: DecimalValue;
  mastery_level: string;
  strengths: string | null;
  improvements: string | null;
  rubric_breakdown: {
    criteria_scores?: Record<string, string>;
    progress_dimensions?: Record<string, string>;
    score_reasoning?: string;
    evidence_cited?: string[];
    weaknesses?: string[];
    recommended_improvements?: string[];
    completed_activity_count?: number;
    provider_model?: string;
  };
  created_at: string;
}

export interface LearningEvaluationSubmissionResponse {
  evaluation: LearningEvaluationRecord;
  metadata: AgentMetadata;
}

export interface AgentInteractionHistoryItem {
  id: string;
  session_id: string;
  user_id: string;
  turn_number: number;
  agent_type: string;
  interaction_type: string;
  user_prompt: string;
  agent_response: string;
  provider_model: string | null;
  status: string;
  tokens_used: number | null;
  latency_ms: number | null;
  created_at: string;
}

// ---------------------------------------------------------------------------
// Frameworks, Reflections, Missions, Results, Progress & Comparison
// ---------------------------------------------------------------------------

export type FrameworkType = 'swot' | 'customer_segmentation' | 'break_even';

export interface FrameworkAnalysis {
  id: string;
  session_id: string;
  user_id: string;
  mission_id: string | null;
  framework_type: FrameworkType;
  title: string;
  content_json: Record<string, unknown>;
  calculated_metrics_json: Record<string, unknown>;
  summary_notes: string;
  revision_number: number;
  revision_history: Record<string, unknown>[];
  created_at: string;
  updated_at: string;
}

export interface ReflectionRecord {
  id: string;
  session_id: string;
  user_id: string;
  mission_id: string | null;
  decision_id: string | null;
  decision_made: string;
  decision_reasoning: string;
  expected_outcome: string;
  actual_outcome: string;
  key_learning: string;
  next_time_change: string;
  revision_number: number;
  revision_history: Record<string, unknown>[];
  created_at: string;
  updated_at: string;
}

export interface MissionObjectiveCheckItem {
  key: string;
  label: string;
  is_met: boolean;
  required_action: string;
  target_route_suffix: string;
  current_value: string;
  required_value: string;
  missing_explanation: string | null;
}

export interface MissionProgressItem {
  progress_id: string;
  mission_id: string;
  code: string;
  title: string;
  description: string;
  mission_type: string;
  sequence_order: number;
  target_turn: number;
  objectives_json: Record<string, unknown>;
  status: 'locked' | 'in_progress' | 'completed';
  started_at: string | null;
  completed_at: string | null;
  completion_evidence: Record<string, unknown>;
  objective_checks?: MissionObjectiveCheckItem[];
  ready_to_complete?: boolean;
  observed_evidence?: Record<string, unknown>;
}

export interface MissionCompletionResponse {
  completed_mission: MissionProgressItem;
  next_mission: MissionProgressItem | null;
}

export interface SessionResultRecord {
  id: string;
  session_id: string;
  user_id: string;
  scenario_id: string;
  final_cash_balance: DecimalValue;
  total_revenue: DecimalValue;
  total_profit: DecimalValue;
  final_market_share: DecimalValue;
  overall_score: DecimalValue;
  financial_score: DecimalValue;
  marketing_score: DecimalValue;
  crisis_score: DecimalValue;
  learning_mastery_score: DecimalValue;
  outcome_status: string;
  executive_summary: string | null;
  highlights_json: Record<string, unknown>;
  created_at: string;
}

export interface SessionFullResultResponse {
  session: GameSessionSummary;
  is_completed: boolean;
  persisted_result: SessionResultRecord | null;
  simulated_outcomes: Record<string, unknown>;
  business_state: BusinessState;
  snapshots: MetricSnapshot[];
  decisions: StudentDecision[];
  campaigns: CampaignExecutionResult[];
  crises: CrisisEventSummary[];
  missions: MissionProgressItem[];
  reflections: ReflectionRecord[];
  evaluations: LearningEvaluationRecord[];
  ai_observations: Record<string, unknown>;
}

export interface ConceptMasteryItem {
  concept_id: string;
  concept_slug: string;
  concept_name: string;
  latest_score: DecimalValue;
  mastery_level: string;
  evaluation_count: number;
  last_evaluated_at: string;
}

export interface LearningTrendPoint {
  evaluation_id: string;
  session_id: string;
  evaluation_scope: string;
  score: DecimalValue;
  mastery_level: string;
  created_at: string;
}

export interface LearnerProgressDashboard {
  total_sessions_started: number;
  sessions_completed: number;
  missions_completed: number;
  total_missions_tracked: number;
  mission_completion_rate: DecimalValue | null;
  total_evaluations: number;
  average_evaluation_score: DecimalValue | null;
  dimension_averages: Record<string, DecimalValue | null>;
  concept_mastery: ConceptMasteryItem[];
  learning_trends: LearningTrendPoint[];
  evaluation_history: LearningEvaluationRecord[];
  recent_activity: Record<string, unknown>[];
  methodology_notes: Record<string, string>;
}

export interface MetricDelta {
  baseline_value: DecimalValue;
  compared_value: DecimalValue;
  absolute_diff: DecimalValue;
  percent_change: DecimalValue | null;
}

export interface ComparedSessionSummary {
  session_id: string;
  session_number: number;
  status: string;
  current_turn: number;
  final_cash_balance: DecimalValue;
  cumulative_revenue: DecimalValue;
  cumulative_expenses: DecimalValue;
  net_profit: DecimalValue;
  total_orders: number;
  delivery_capacity: number;
  customer_satisfaction: DecimalValue;
  decisions_count: number;
  campaigns_launched: number;
  crises_responded: number;
  average_evaluation_score: DecimalValue | null;
  dimension_averages: Record<string, DecimalValue | null>;
}

export interface SessionPairDelta {
  baseline_session_id: string;
  compared_session_id: string;
  financial_deltas: Record<string, MetricDelta>;
  operational_deltas: Record<string, MetricDelta>;
  strategy_notes: string[];
}

export interface SessionComparisonResponse {
  scenario_slug: string;
  initial_capital: DecimalValue;
  currency_code: string;
  sessions: ComparedSessionSummary[];
  deltas_vs_baseline: SessionPairDelta[];
  disclaimer: string;
}
