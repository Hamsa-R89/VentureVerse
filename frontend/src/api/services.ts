import { apiRequest } from './client';
import type {
  AgentInteractionHistoryItem,
  AuthUser,
  BoardroomReport,
  BudgetValidationResponse,
  BusinessConcept,
  BusinessMentorResponse,
  BusinessState,
  CampaignAllocation,
  CampaignDetail,
  CampaignExecutionResult,
  CampaignLaunchResponse,
  CampaignObjective,
  ChannelAllocationInput,
  ConceptConnectionResponse,
  ConceptGraphResponse,
  CrisisDetail,
  CrisisDetectionResponse,
  CrisisEventSummary,
  CrisisResponseExecutionResponse,
  CrisisResponseOption,
  DecisionExecutionResponse,
  DecisionSubmissionPayload,
  FrameworkAnalysis,
  FrameworkType,
  GameSessionDetail,
  GameSessionSummary,
  LearnerMeResponse,
  LearnerProfileUpdatePayload,
  LearnerProgressDashboard,
  LearningEvaluationRecord,
  LearningEvaluationSubmissionResponse,
  LearningJourney,
  LoginResponse,
  MarketingAudience,
  MarketingChannel,
  MetricSnapshot,
  MissionCompletionResponse,
  MissionProgressItem,
  ReflectionRecord,
  RegisterResponse,
  ScenarioDetail,
  ScenarioSummary,
  SessionComparisonResponse,
  SessionFullResultResponse,
  SessionResultRecord,
  StakeholderPerspective,
  StudentDecision,
} from '../types/api';

// ---------------------------------------------------------------------------
// Auth & Learner
// ---------------------------------------------------------------------------

export const authApi = {
  register: (payload: { full_name: string; email: string; password: string; role?: 'learner' | 'educator' }) =>
    apiRequest<RegisterResponse>('/auth/register', { method: 'POST', body: payload, skipAuth: true }),
  login: (payload: { email: string; password: string }) =>
    apiRequest<LoginResponse>('/auth/login', { method: 'POST', body: payload, skipAuth: true }),
  me: () => apiRequest<AuthUser>('/auth/me'),
  logout: (refreshToken?: string | null) =>
    apiRequest<{ message: string }>('/auth/logout', {
      method: 'POST',
      body: refreshToken ? { refresh_token: refreshToken } : {},
      skipRefresh: true,
    }),
};

export const learnerApi = {
  getMe: () => apiRequest<LearnerMeResponse>('/learners/me'),
  updateMe: (payload: LearnerProfileUpdatePayload) =>
    apiRequest<LearnerMeResponse>('/learners/me', { method: 'PATCH', body: payload }),
  changePassword: (payload: { current_password: string; new_password: string }) =>
    apiRequest<{ message: string }>('/learners/me/change-password', { method: 'POST', body: payload }),
  getProgress: () => apiRequest<LearnerProgressDashboard>('/learners/me/progress'),
};

// ---------------------------------------------------------------------------
// Scenarios, Journeys & Concept Graph
// ---------------------------------------------------------------------------

export const scenarioApi = {
  listJourneys: () => apiRequest<LearningJourney[]>('/scenarios/journeys'),
  listScenarios: () => apiRequest<ScenarioSummary[]>('/scenarios'),
  getScenario: (slug: string) => apiRequest<ScenarioDetail>(`/scenarios/${slug}`),
  getConcepts: (slug: string) => apiRequest<BusinessConcept[]>(`/scenarios/${slug}/concepts`),
  getConceptGraph: (slug: string) => apiRequest<ConceptGraphResponse>(`/scenarios/${slug}/concept-graph`),
};

// ---------------------------------------------------------------------------
// Game Sessions, Decisions, Snapshots, Missions, Results & Comparison
// ---------------------------------------------------------------------------

export const sessionApi = {
  list: () => apiRequest<GameSessionSummary[]>('/sessions'),
  create: (scenarioSlug = 'quickbite-bengaluru') =>
    apiRequest<GameSessionDetail>('/sessions', {
      method: 'POST',
      body: { scenario_slug: scenarioSlug },
    }),
  get: (sessionId: string) => apiRequest<GameSessionDetail>(`/sessions/${sessionId}`),
  resume: (sessionId: string) =>
    apiRequest<GameSessionDetail>(`/sessions/${sessionId}/resume`, { method: 'POST' }),
  complete: (sessionId: string) =>
    apiRequest<{ session: GameSessionSummary; result: SessionResultRecord }>(
      `/sessions/${sessionId}/complete`,
      { method: 'POST' },
    ),
  replay: (sessionId: string) =>
    apiRequest<GameSessionDetail>(`/sessions/${sessionId}/replay`, { method: 'POST' }),
  getState: (sessionId: string) => apiRequest<BusinessState>(`/sessions/${sessionId}/state`),
  submitDecision: (sessionId: string, payload: DecisionSubmissionPayload) =>
    apiRequest<DecisionExecutionResponse>(`/sessions/${sessionId}/decisions`, {
      method: 'POST',
      body: payload,
      headers: payload.idempotency_key ? { 'Idempotency-Key': payload.idempotency_key } : undefined,
    }),
  listDecisions: (sessionId: string) => apiRequest<StudentDecision[]>(`/sessions/${sessionId}/decisions`),
  listSnapshots: (sessionId: string) => apiRequest<MetricSnapshot[]>(`/sessions/${sessionId}/snapshots`),
  listMissions: (sessionId: string) => apiRequest<MissionProgressItem[]>(`/sessions/${sessionId}/missions`),
  completeMission: (sessionId: string, missionId: string) =>
    apiRequest<MissionCompletionResponse>(`/sessions/${sessionId}/missions/${missionId}/complete`, {
      method: 'POST',
    }),
  resumeMission: (sessionId: string, missionId: string) =>
    apiRequest<MissionProgressItem>(`/sessions/${sessionId}/missions/${missionId}/resume`, {
      method: 'POST',
    }),
  getResult: (sessionId: string) => apiRequest<SessionFullResultResponse>(`/sessions/${sessionId}/result`),
  compare: (sessionIds: string[]) =>
    apiRequest<SessionComparisonResponse>(
      `/sessions/compare?session_ids=${encodeURIComponent(sessionIds.join(','))}`,
    ),
};

// ---------------------------------------------------------------------------
// Marketing Arena
// ---------------------------------------------------------------------------

export const marketingApi = {
  listAudiences: () => apiRequest<MarketingAudience[]>('/marketing/audiences'),
  listChannels: () => apiRequest<MarketingChannel[]>('/marketing/channels'),
  listCampaigns: (sessionId: string) =>
    apiRequest<CampaignDetail[]>(`/marketing/sessions/${sessionId}/campaigns`),
  validateBudget: (
    sessionId: string,
    payload: {
      objective: CampaignObjective;
      audience_slug: string;
      total_budget: number;
      allocations: ChannelAllocationInput[];
    },
  ) =>
    apiRequest<BudgetValidationResponse>(`/marketing/sessions/${sessionId}/campaigns/validate-budget`, {
      method: 'POST',
      body: payload,
    }),
  createCampaign: (
    sessionId: string,
    payload: {
      name: string;
      objective: CampaignObjective;
      audience_slug: string;
      total_budget: number;
      allocations: ChannelAllocationInput[];
    },
  ) =>
    apiRequest<CampaignDetail>(`/marketing/sessions/${sessionId}/campaigns`, {
      method: 'POST',
      body: payload,
    }),
  updateDraft: (
    campaignId: string,
    payload: Partial<{
      name: string;
      objective: CampaignObjective;
      audience_slug: string;
      total_budget: number;
      allocations: ChannelAllocationInput[];
    }>,
  ) =>
    apiRequest<CampaignDetail>(`/marketing/campaigns/${campaignId}`, {
      method: 'PATCH',
      body: payload,
    }),
  launchCampaign: (campaignId: string, payload: { idempotency_key?: string; rationale?: string }) =>
    apiRequest<CampaignLaunchResponse>(`/marketing/campaigns/${campaignId}/launch`, {
      method: 'POST',
      body: payload,
      headers: payload.idempotency_key ? { 'Idempotency-Key': payload.idempotency_key } : undefined,
    }),
  getPerformance: (campaignId: string) =>
    apiRequest<CampaignExecutionResult>(`/marketing/campaigns/${campaignId}/performance`),
  getChannels: (campaignId: string) =>
    apiRequest<CampaignAllocation[]>(`/marketing/campaigns/${campaignId}/channels`),
  getHistory: (sessionId: string) =>
    apiRequest<CampaignDetail[]>(`/marketing/sessions/${sessionId}/history`),
};

// ---------------------------------------------------------------------------
// Boardroom Crisis
// ---------------------------------------------------------------------------

export const crisisApi = {
  detect: (sessionId: string) =>
    apiRequest<CrisisDetectionResponse>(`/crises/sessions/${sessionId}/detect`, { method: 'POST' }),
  listActive: (sessionId: string) =>
    apiRequest<CrisisEventSummary[]>(`/crises/sessions/${sessionId}/active`),
  listHistory: (sessionId: string) =>
    apiRequest<CrisisEventSummary[]>(`/crises/sessions/${sessionId}/history`),
  getDetail: (crisisId: string) => apiRequest<CrisisDetail>(`/crises/${crisisId}`),
  getReport: (crisisId: string) => apiRequest<BoardroomReport>(`/crises/${crisisId}/report`),
  getStakeholders: (crisisId: string) =>
    apiRequest<StakeholderPerspective[]>(`/crises/${crisisId}/stakeholders`),
  getOptions: (crisisId: string) =>
    apiRequest<CrisisResponseOption[]>(`/crises/${crisisId}/options`),
  respond: (
    crisisId: string,
    payload: { option_code: string; reasoning: string; idempotency_key?: string },
  ) =>
    apiRequest<CrisisResponseExecutionResponse>(`/crises/${crisisId}/respond`, {
      method: 'POST',
      body: payload,
      headers: payload.idempotency_key ? { 'Idempotency-Key': payload.idempotency_key } : undefined,
    }),
};

// ---------------------------------------------------------------------------
// AI Agents (Concept Connector, Business Mentor, Learning Evaluator)
// ---------------------------------------------------------------------------

export const aiApi = {
  connectConcepts: (
    sessionId: string,
    payload: { source_concept_slug: string; target_concept_slug: string; learner_explanation: string },
  ) =>
    apiRequest<ConceptConnectionResponse>(`/ai/sessions/${sessionId}/concept-connect`, {
      method: 'POST',
      body: payload,
    }),
  askMentor: (
    sessionId: string,
    payload: {
      question: string;
      focus_area?: 'general' | 'finance' | 'marketing' | 'operations' | 'hr' | 'technology' | 'crisis';
    },
  ) =>
    apiRequest<BusinessMentorResponse>(`/ai/sessions/${sessionId}/mentor`, {
      method: 'POST',
      body: payload,
    }),
  evaluate: (
    sessionId: string,
    payload: {
      evaluation_scope: 'decision' | 'mission' | 'concept' | 'crisis' | 'session_final';
      learner_submission: string;
      concept_slug?: string;
      decision_id?: string;
      reflection_id?: string;
    },
  ) =>
    apiRequest<LearningEvaluationSubmissionResponse>(`/ai/sessions/${sessionId}/evaluate`, {
      method: 'POST',
      body: payload,
    }),
  listInteractions: (sessionId: string, agentType?: string) => {
    const query = agentType ? `?agent_type=${encodeURIComponent(agentType)}` : '';
    return apiRequest<AgentInteractionHistoryItem[]>(`/ai/sessions/${sessionId}/interactions${query}`);
  },
  listEvaluations: (sessionId: string, includeSuperseded = true) =>
    apiRequest<LearningEvaluationRecord[]>(
      `/ai/sessions/${sessionId}/evaluations?include_superseded=${includeSuperseded}`,
    ),
};

// ---------------------------------------------------------------------------
// Theory-to-Reality Frameworks & Learner Reflections
// ---------------------------------------------------------------------------

export const frameworkApi = {
  list: (sessionId: string, frameworkType?: FrameworkType) => {
    const query = frameworkType ? `?framework_type=${frameworkType}` : '';
    return apiRequest<FrameworkAnalysis[]>(`/sessions/${sessionId}/frameworks${query}`);
  },
  create: (
    sessionId: string,
    payload: {
      framework_type: FrameworkType;
      title: string;
      mission_id?: string | null;
      content_json: Record<string, unknown>;
      summary_notes: string;
    },
  ) =>
    apiRequest<FrameworkAnalysis>(`/sessions/${sessionId}/frameworks`, {
      method: 'POST',
      body: payload,
    }),
  update: (
    analysisId: string,
    payload: Partial<{
      title: string;
      content_json: Record<string, unknown>;
      summary_notes: string;
    }>,
  ) =>
    apiRequest<FrameworkAnalysis>(`/frameworks/${analysisId}`, {
      method: 'PATCH',
      body: payload,
    }),
};

export const reflectionApi = {
  list: (sessionId: string) => apiRequest<ReflectionRecord[]>(`/sessions/${sessionId}/reflections`),
  create: (
    sessionId: string,
    payload: {
      mission_id?: string | null;
      decision_id?: string | null;
      decision_made: string;
      decision_reasoning: string;
      expected_outcome: string;
      actual_outcome: string;
      key_learning: string;
      next_time_change: string;
    },
  ) =>
    apiRequest<ReflectionRecord>(`/sessions/${sessionId}/reflections`, {
      method: 'POST',
      body: payload,
    }),
  update: (
    reflectionId: string,
    payload: Partial<{
      decision_made: string;
      decision_reasoning: string;
      expected_outcome: string;
      actual_outcome: string;
      key_learning: string;
      next_time_change: string;
    }>,
  ) =>
    apiRequest<ReflectionRecord>(`/reflections/${reflectionId}`, {
      method: 'PATCH',
      body: payload,
    }),
};
