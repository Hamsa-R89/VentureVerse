import { apiRequest } from './client';

export interface CompanyEmployee {
  id: string;
  name: string;
  role_key: string;
  role_title: string;
  department: string;
  room_id: string;
  responsibilities: string;
  work_status: string;
  current_task: string;
  salary_inr: string;
  morale: number;
  avatar_color: string;
}

export interface CompanyAssignment {
  id: string;
  employee_id: string | null;
  department: string;
  room_id: string;
  title: string;
  context: string;
  objective: string;
  budget_limit_inr: string;
  status: 'open' | 'in_progress' | 'completed';
  due_turn: number;
  reward_xp: number;
  result_summary: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface NaturalLanguageDecision {
  id: string;
  session_id: string;
  assignment_id: string | null;
  idempotency_key: string;
  raw_text: string;
  parsed_intent: string;
  department: string;
  proposed_operation_json: Record<string, unknown>;
  validation_status: 'valid' | 'rejected';
  validation_notes: string;
  requires_confirmation: boolean;
  status: 'pending_confirmation' | 'executed' | 'cancelled' | 'rejected';
  confirmed_at: string | null;
  executed_decision_id: string | null;
  simulation_outcome_json: Record<string, unknown> | null;
  created_at: string;
}

export interface CompanyMessage {
  id: string;
  employee_id: string | null;
  assignment_id: string | null;
  proposed_decision_id: string | null;
  sender_type: 'employee' | 'founder' | 'system';
  sender_name: string;
  sender_role: string;
  department: string;
  room_id: string;
  body: string;
  ai_source: string;
  is_read: boolean;
  created_at: string;
}

export interface RoomActivityStatus {
  room_id: string;
  department: string;
  unread_messages: number;
  open_assignments: number;
  employee_count: number;
  meeting_active: boolean;
  crisis_active: boolean;
  status_label: string;
}

export interface StoryChapterInfo {
  chapter_number: number;
  title: string;
  objective: string;
  completed: boolean;
  current: boolean;
}

export interface CompanyState {
  session_id: string;
  startup_id: string | null;
  startup_name: string;
  industry_code: string;
  turn_number: number;
  cash_balance: string;
  cumulative_revenue: string;
  cumulative_expenses: string;
  active_customers: number;
  team_morale: string;
  brand_reputation: string;
  customer_satisfaction: string;
  unread_count: number;
  open_assignments_count: number;
  active_crises_count: number;
  story_chapter: number;
  story_chapters: StoryChapterInfo[];
  employees: CompanyEmployee[];
  assignments: CompanyAssignment[];
  messages: CompanyMessage[];
  pending_decisions: NaturalLanguageDecision[];
  room_activity: Record<string, RoomActivityStatus>;
}

export interface SendMessageResponse {
  founder_message: CompanyMessage;
  reply_message: CompanyMessage;
  proposed_decision: NaturalLanguageDecision | null;
}

export interface ConfirmDecisionResponse {
  decision: NaturalLanguageDecision;
  manager_followup: CompanyMessage;
  cash_before: string;
  cash_after: string;
  turn_after: number;
  xp_awarded: number;
  assignment_completed: boolean;
}

export const companyApi = {
  getState: (sessionId?: string | null) =>
    apiRequest<CompanyState>(
      sessionId ? `/company/state?session_id=${encodeURIComponent(sessionId)}` : '/company/state',
    ),

  sendMessage: (payload: {
    session_id?: string | null;
    employee_id: string;
    assignment_id?: string | null;
    body: string;
    idempotency_key?: string;
  }) =>
    apiRequest<SendMessageResponse>('/company/messages', {
      method: 'POST',
      body: payload,
    }),

  markMessageRead: (messageId: string) =>
    apiRequest<CompanyMessage>(`/company/messages/${messageId}/read`, { method: 'POST' }),

  proposeDecision: (payload: {
    session_id?: string | null;
    employee_id?: string | null;
    assignment_id?: string | null;
    raw_text: string;
    idempotency_key: string;
  }) =>
    apiRequest<NaturalLanguageDecision>('/company/decisions/propose', {
      method: 'POST',
      body: payload,
    }),

  confirmDecision: (decisionId: string) =>
    apiRequest<ConfirmDecisionResponse>(`/company/decisions/${decisionId}/confirm`, {
      method: 'POST',
    }),

  cancelDecision: (decisionId: string) =>
    apiRequest<NaturalLanguageDecision>(`/company/decisions/${decisionId}/cancel`, {
      method: 'POST',
    }),

  hireEmployee: (payload: {
    session_id?: string | null;
    name: string;
    role_title: string;
    department: 'Marketing' | 'Finance' | 'Sales' | 'Product' | 'Operations' | 'HR' | 'Support';
    salary_inr: number;
  }) =>
    apiRequest<CompanyEmployee>('/company/employees/hire', {
      method: 'POST',
      body: payload,
    }),

  getJourney: (sessionId?: string | null) =>
    apiRequest<FounderJourneyState>(
      sessionId ? `/company/journey?session_id=${encodeURIComponent(sessionId)}` : '/company/journey',
    ),

  saveProjectBudget: (payload: {
    session_id?: string | null;
    project_name: string;
    marketing_budget_inr: number;
    operations_budget_inr: number;
    product_budget_inr: number;
    hr_budget_inr: number;
    expected_revenue_inr: number;
  }) =>
    apiRequest<FounderJourneyState>('/company/journey/budget', {
      method: 'POST',
      body: payload,
    }),

  advanceJourneyStage: (payload: { session_id?: string | null; stage_number: number; note?: string }) =>
    apiRequest<FounderJourneyState>('/company/journey/advance', {
      method: 'POST',
      body: payload,
    }),

  listDelegations: (sessionId?: string | null) =>
    apiRequest<DelegatedTaskItem[]>(
      sessionId ? `/company/delegations?session_id=${encodeURIComponent(sessionId)}` : '/company/delegations',
    ),

  createDelegation: (payload: {
    session_id?: string | null;
    employee_id: string;
    department: string;
    title: string;
    instructions: string;
    priority: 'low' | 'medium' | 'high';
    due_turn: number;
  }) =>
    apiRequest<DelegatedTaskItem>('/company/delegations', {
      method: 'POST',
      body: payload,
    }),

  advanceDelegation: (
    taskId: string,
    payload: { action: 'progress' | 'complete' | 'mark_late_failed'; founder_review_note?: string },
  ) =>
    apiRequest<DelegatedTaskItem>(`/company/delegations/${taskId}/advance`, {
      method: 'POST',
      body: payload,
    }),

  getBoardroomMeeting: (sessionId?: string | null) =>
    apiRequest<StakeholderMeetingItem>(
      sessionId ? `/company/boardroom?session_id=${encodeURIComponent(sessionId)}` : '/company/boardroom',
    ),

  respondBoardroom: (
    meetingId: string,
    payload: {
      project_proposal_summary: string;
      proposed_budget_inr: number;
      expected_revenue_inr: number;
      funding_requested_inr: number;
      equity_offered_percent: number;
      answers: Record<string, string>;
    },
  ) =>
    apiRequest<StakeholderMeetingItem>(`/company/boardroom/${meetingId}/respond`, {
      method: 'POST',
      body: payload,
    }),

  finalizeBoardroom: (
    meetingId: string,
    payload: { decision: 'approve_with_investment' | 'self_fund_lean' | 'defer' },
  ) =>
    apiRequest<StakeholderMeetingItem>(`/company/boardroom/${meetingId}/finalize`, {
      method: 'POST',
      body: payload,
    }),

  evaluateCrisis: (sessionId?: string | null) =>
    apiRequest<MultiDeptCrisisItem>(
      sessionId ? `/company/crises/evaluate?session_id=${encodeURIComponent(sessionId)}` : '/company/crises/evaluate',
      { method: 'POST' },
    ),

  resolveCrisis: (
    crisisId: string,
    payload: { selected_departments: string[]; delegate_to_managers: boolean; founder_plan_summary: string },
  ) =>
    apiRequest<MultiDeptCrisisItem>(`/company/crises/${crisisId}/resolve`, {
      method: 'POST',
      body: payload,
    }),

  executeDepartmentAction: (payload: {
    session_id?: string | null;
    department: 'Finance' | 'Marketing' | 'Sales' | 'Product' | 'Operations' | 'HR' | 'Support';
    action_key: string;
    budget_inr: number;
    notes?: string;
  }) =>
    apiRequest<DepartmentActionResult>('/company/departments/action', {
      method: 'POST',
      body: payload,
    }),

  listScenarios: (sessionId?: string | null) =>
    apiRequest<CompanyScenarioEvent[]>(
      sessionId ? `/company/scenarios?session_id=${encodeURIComponent(sessionId)}` : '/company/scenarios',
    ),

  generateScenario: (payload: {
    session_id?: string | null;
    category?: string | null;
    department?: string | null;
    stakeholder_type?: string | null;
    customer_personality?: string | null;
  }) =>
    apiRequest<CompanyScenarioEvent>('/company/scenarios/generate', {
      method: 'POST',
      body: payload,
    }),

  discussScenario: (eventId: string, payload: { message: string }) =>
    apiRequest<DiscussScenarioResponse>(`/company/scenarios/${eventId}/discuss`, {
      method: 'POST',
      body: payload,
    }),

  resolveScenario: (
    eventId: string,
    payload: { option_key?: string | null; custom_response?: string | null },
  ) =>
    apiRequest<ResolveScenarioResponse>(`/company/scenarios/${eventId}/resolve`, {
      method: 'POST',
      body: payload,
    }),

  escalateScenarios: (sessionId?: string | null) =>
    apiRequest<EscalationCheckResponse>(
      sessionId
        ? `/company/scenarios/escalate-check?session_id=${encodeURIComponent(sessionId)}`
        : '/company/scenarios/escalate-check',
      { method: 'POST' },
    ),
};

export interface FounderStageItem {
  stage_number: number;
  title: string;
  simple_goal: string;
  why_it_matters: string;
  target_tab: string;
  target_room: string;
  completed: boolean;
  current: boolean;
  outcome_note: string | null;
}

export interface FounderJourneyState {
  session_id: string;
  startup_name: string;
  current_stage: number;
  completed_count: number;
  total_stages: number;
  project_name: string | null;
  project_budget: Record<string, string> | null;
  stages: FounderStageItem[];
}

export interface DelegatedTaskItem {
  id: string;
  session_id: string;
  employee_id: string;
  employee_name: string | null;
  employee_role: string | null;
  department: string;
  title: string;
  instructions: string;
  priority: string;
  due_turn: number;
  status: string;
  progress_percent: number;
  employee_response: string;
  outcome_summary: string | null;
  consequence_json: Record<string, unknown> | null;
  completed_at: string | null;
  created_at: string;
}

export interface StakeholderMeetingItem {
  id: string;
  session_id: string;
  title: string;
  stakeholder_name: string;
  stakeholder_role: string;
  project_proposal_summary: string;
  proposed_budget_inr: string;
  expected_revenue_inr: string;
  funding_requested_inr: string;
  status: string;
  questions_json: Array<{ id: string; question: string }>;
  founder_responses_json: Record<string, unknown>;
  negotiated_terms_json: Record<string, string | number>;
  final_decision: string | null;
  simulation_impact_json: Record<string, string> | null;
  completed_at: string | null;
  created_at: string;
}

export interface MultiDeptCrisisItem {
  id: string;
  session_id: string;
  crisis_type: string;
  severity: string;
  title: string;
  description: string;
  trigger_metrics_json: Record<string, string | number>;
  status: string;
  department_contributions_json: Array<{
    department: string;
    manager: string;
    proposal: string;
    cost_inr: string;
    impact: string;
  }>;
  selected_actions_json: Array<Record<string, string>>;
  delegated_task_ids_json: string[];
  final_outcome_json: Record<string, unknown> | null;
  resolved_at: string | null;
  created_at: string;
}

export interface DepartmentActionResult {
  department: string;
  action_key: string;
  summary: string;
  lesson_learned: string;
  cash_before: string;
  cash_after: string;
  active_customers: number;
  team_morale: string;
  customer_satisfaction: string;
  brand_reputation: string;
  xp_awarded: number;
}

export interface ScenarioOption {
  option_key: string;
  label: string;
  description: string;
  approach_type: string;
  estimated_cash_delta_inr: string;
  estimated_revenue_delta_inr: string;
  estimated_expense_delta_inr: string;
  customer_delta: number;
  morale_delta: number;
  reputation_delta: number;
  satisfaction_delta: number;
  quality_score: number;
  learning_takeaway: string;
}

export interface ScenarioConversationTurn {
  speaker_type: string;
  speaker_name: string;
  speaker_role: string;
  message: string;
  follow_up_question?: string | null;
  ai_source: string;
  timestamp: string;
}

export interface CompanyScenarioEvent {
  id: string;
  session_id: string;
  startup_id: string | null;
  template_key: string;
  industry_code: string;
  category: string;
  department: string;
  stakeholder_type: string;
  stakeholder_name: string;
  stakeholder_role: string;
  customer_personality: string | null;
  severity: 'low' | 'medium' | 'high' | 'critical';
  difficulty: 'beginner' | 'intermediate' | 'advanced';
  status: 'open' | 'in_discussion' | 'resolved' | 'escalated' | 'expired';
  turn_triggered: number;
  title: string;
  situation: string;
  why_it_matters: string;
  founder_prompt: string;
  options_json: ScenarioOption[];
  conversation_json: ScenarioConversationTurn[];
  selected_option_key: string | null;
  custom_response: string | null;
  cash_delta_inr: string;
  revenue_delta_inr: string;
  expense_delta_inr: string;
  consequences_json: Record<string, unknown> | null;
  learning_feedback: string | null;
  ai_source: string;
  escalation_count: number;
  unlocked_opportunity_key: string | null;
  resolved_at: string | null;
  created_at: string;
}

export interface DiscussScenarioResponse {
  event: CompanyScenarioEvent;
  stakeholder_reply: string;
  follow_up_question: string;
  reasoning_feedback: string;
  ai_source: string;
}

export interface RecommendedLearningActivity {
  concept: string;
  reason: string;
  route_label: string;
  route_path: string;
}

export interface ResolveScenarioResponse {
  event: CompanyScenarioEvent;
  updated_cash_balance: string;
  updated_revenue: string;
  updated_expenses: string;
  updated_active_customers: number;
  updated_team_morale: string;
  updated_brand_reputation: string;
  xp_awarded: number;
  learning_feedback: string;
  recommended_learning_activity?: RecommendedLearningActivity | null;
  unlocked_opportunity: CompanyScenarioEvent | null;
}

export interface EscalationCheckResponse {
  escalated_count: number;
  escalated_events: CompanyScenarioEvent[];
  updated_cash_balance: string;
  updated_brand_reputation: string;
}
