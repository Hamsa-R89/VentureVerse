import { apiRequest } from './client';
import type { DecimalValue } from '../types/api';

export interface IndustryConfiguration {
  id: string;
  code: string;
  name: string;
  description: string;
  revenue_model: string;
  default_currency: string;
  pricing_unit_label: string;
  capacity_unit_label: string;
  default_departments_json: Array<{ slug: string; name: string; description: string; kpis?: string[] }>;
  simulation_defaults_json: Record<string, unknown>;
  kpi_definitions_json: Array<{ key: string; label: string; unit: string }>;
  crisis_rules_json: Array<Record<string, unknown>>;
  mission_templates_json: Array<Record<string, unknown>>;
}

export interface StartupBusinessModel {
  id: string;
  startup_id: string;
  value_proposition: string;
  customer_segments_json: string[];
  channels_json: string[];
  customer_relationships_json: string[];
  revenue_streams_json: string[];
  key_resources_json: string[];
  key_activities_json: string[];
  key_partners_json: string[];
  cost_structure_json: string[];
  products_services_json: string[];
  competitor_assumptions_json: string[];
  key_risks_json: string[];
  ai_recommendations_json: string[];
  follow_up_questions_json: string[];
  user_approved: boolean;
  approved_at: string | null;
  revision_number: number;
}

export interface StartupRecord {
  id: string;
  owner_user_id: string;
  industry_config_id: string;
  scenario_id: string;
  name: string;
  slug: string;
  tagline: string | null;
  idea_summary: string;
  problem_statement: string | null;
  target_customers: string | null;
  proposed_solution: string | null;
  industry_name: string;
  business_model_type: string;
  geographic_market: string;
  revenue_model: string;
  initial_capital: DecimalValue;
  currency_code: string;
  is_tutorial: boolean;
  status: 'draft' | 'active' | 'archived';
  configuration_json: Record<string, unknown>;
  assumptions_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface StartupDetail {
  startup: StartupRecord;
  industry_config: IndustryConfiguration;
  business_model: StartupBusinessModel | null;
  active_session_id: string | null;
  sessions_count: number;
  analysis_source?: string;
}

export interface StartupIdeaPayload {
  name: string;
  idea_summary: string;
  problem_statement?: string;
  target_customers?: string;
  proposed_solution?: string;
  industry: string;
  industry_code?: string;
  business_model_type?: string;
  geographic_market?: string;
  products_or_services?: string[];
  revenue_model_notes?: string;
  initial_capital?: number;
  business_goals?: string;
}

export interface TutorialDecisionGuideItem {
  decision_name: string;
  meaning: string;
  why_needed: string;
  cost_impact: string;
  wrong_decision_risk: string;
  affected_metrics: string[];
  where_to_execute: string;
  how_to_verify: string;
}

export interface TutorialLesson {
  lesson_number: number;
  title: string;
  summary: string;
  concepts_covered: string[];
  guidance_points: string[];
  target_route_suffix: string;
  target_action_label: string;
  decision_guides: TutorialDecisionGuideItem[];
}

export interface TutorialProgress {
  id: string;
  user_id: string;
  startup_id: string | null;
  session_id: string | null;
  tutorial_slug: string;
  current_lesson: number;
  completed_lessons_json: number[];
  skipped_lessons_json: number[];
  status: 'not_started' | 'in_progress' | 'paused' | 'completed';
  started_at: string | null;
  completed_at: string | null;
  restart_count: number;
}

export interface TutorialState {
  title: string;
  subtitle: string;
  progress: TutorialProgress | null;
  lessons: TutorialLesson[];
  live_metrics: Record<string, unknown>;
  completion_summary: {
    lessons_completed_count: number;
    total_lessons: number;
    completion_percent: number;
    missions_completed: number;
    decisions_executed: number;
    concepts_practiced: number;
    financial_metrics_understood: string[];
    operational_metrics_understood: string[];
    areas_needing_improvement: string[];
    ready_for_own_startup: boolean;
  };
}

export type AdvisorRole = 'strategy' | 'finance' | 'marketing' | 'operations' | 'hr' | 'technology';

export interface AdvisorRecommendationRecord {
  id: string;
  startup_id: string | null;
  session_id: string;
  user_id: string;
  advisor_role: AdvisorRole;
  turn_number: number;
  summary: string;
  recommendations_json: string[];
  cited_metrics_json: Record<string, string>;
  assumptions_json: string[];
  missing_info_json: string[];
  status: string;
  created_at: string;
}

export interface SpecialistAdvisorResponse {
  recommendation: AdvisorRecommendationRecord;
  output: {
    advisor_role: AdvisorRole;
    executive_summary: string;
    recommendations: string[];
    cited_actual_metrics: Record<string, string>;
    assumptions_clearly_labeled: string[];
    missing_information: string[];
    suggested_next_workspace: string;
  };
  provider_model: string | null;
  tokens_used: number | null;
  latency_ms: number | null;
}

export const tutorialApi = {
  getQuickBite: () => apiRequest<TutorialState>('/tutorial/quickbite'),
  startQuickBite: () => apiRequest<TutorialState>('/tutorial/quickbite/start', { method: 'POST' }),
  updateProgress: (payload: {
    current_lesson?: number;
    complete_lesson?: number;
    skip_lesson?: number;
    status?: 'in_progress' | 'paused' | 'completed';
  }) =>
    apiRequest<TutorialState>('/tutorial/quickbite/progress', {
      method: 'PATCH',
      body: payload,
    }),
  restartQuickBite: () => apiRequest<TutorialState>('/tutorial/quickbite/restart', { method: 'POST' }),
};

export const startupApi = {
  listIndustries: () => apiRequest<IndustryConfiguration[]>('/industries'),
  list: () => apiRequest<StartupDetail[]>('/startups'),
  get: (startupId: string) => apiRequest<StartupDetail>(`/startups/${startupId}`),
  analyzeIdea: (payload: StartupIdeaPayload) =>
    apiRequest<StartupDetail>('/startups/analyze-idea', {
      method: 'POST',
      body: payload,
    }),
  updateConfig: (
    startupId: string,
    payload: {
      name?: string;
      tagline?: string;
      initial_capital?: number;
      geographic_market?: string;
      value_proposition?: string;
      customer_segments_json?: string[];
      channels_json?: string[];
      revenue_streams_json?: string[];
      cost_structure_json?: string[];
      key_risks_json?: string[];
    },
  ) =>
    apiRequest<StartupDetail>(`/startups/${startupId}`, {
      method: 'PATCH',
      body: payload,
    }),
  approveAndLaunch: (startupId: string) =>
    apiRequest<{ startup: StartupRecord; business_model: StartupBusinessModel; session_id: string }>(
      `/startups/${startupId}/approve`,
      { method: 'POST' },
    ),
  updateStatus: (startupId: string, status: 'active' | 'archived') =>
    apiRequest<StartupDetail>(`/startups/${startupId}/status`, {
      method: 'PATCH',
      body: { status },
    }),
};

export const advisorApi = {
  consult: (sessionId: string, payload: { advisor_role: AdvisorRole; question: string }) =>
    apiRequest<SpecialistAdvisorResponse>(`/ai/sessions/${sessionId}/advisors`, {
      method: 'POST',
      body: payload,
    }),
  list: (sessionId: string, advisorRole?: AdvisorRole) =>
    apiRequest<AdvisorRecommendationRecord[]>(
      `/ai/sessions/${sessionId}/advisors${advisorRole ? `?advisor_role=${advisorRole}` : ''}`,
    ),
};
