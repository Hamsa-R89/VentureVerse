import type { GameSessionSummary, LearnerProgressDashboard } from '../types/api';

export type GuidedStageId =
  | 'choose_journey'
  | 'startup_intro'
  | 'first_decision'
  | 'marketing_campaign'
  | 'concept_connection'
  | 'boardroom_crisis'
  | 'ai_mentor_reflection'
  | 'create_own_startup';

export interface GuidedStageConfig {
  id: GuidedStageId;
  order: number;
  title: string;
  shortTitle: string;
  description: string;
  whyItMatters: string;
  prerequisites: GuidedStageId[];
  completionEvidence: string;
  routeForSession: (sessionId: string | null) => string;
  primaryActionLabel: string;
  nextStageId: GuidedStageId | null;
  helpText: string;
}

export const GUIDED_JOURNEY_STAGES: GuidedStageConfig[] = [
  {
    id: 'choose_journey',
    order: 1,
    title: 'Choose Your Startup Adventure',
    shortTitle: 'Choose Journey',
    description: 'Pick between the QuickBite Bengaluru Guided Tutorial or building your own startup in any industry.',
    whyItMatters: 'Selecting your starting world ensures every lesson, KPI, and advisor adapts to your goal.',
    prerequisites: [],
    completionEvidence: 'Launch your first QuickBite tutorial session or approve a custom startup.',
    routeForSession: () => '/choose-journey',
    primaryActionLabel: 'Choose Your Journey',
    nextStageId: 'startup_intro',
    helpText: 'New to startup simulations? Start with QuickBite Bengaluru — you can create your own startup anytime.',
  },
  {
    id: 'startup_intro',
    order: 2,
    title: 'Understand Your Startup & Seed Capital',
    shortTitle: 'Startup Briefing',
    description: 'Explore your startup headquarters, starting ₹5,00,000 capital, departments, and mission objectives.',
    whyItMatters: 'Knowing how revenue, expenses, and capacity interact prevents costly Turn 1 mistakes.',
    prerequisites: ['choose_journey'],
    completionEvidence: 'Open your active Startup Hub or Tutorial Lesson 1.',
    routeForSession: (sid) => (sid ? `/sessions/${sid}/hub` : '/tutorial'),
    primaryActionLabel: 'Enter Startup Hub',
    nextStageId: 'first_decision',
    helpText: 'Inspect cash balance, active customers, and delivery/team capacity before spending capital.',
  },
  {
    id: 'first_decision',
    order: 3,
    title: 'Execute Your First Business Decision',
    shortTitle: 'First Decision',
    description: 'Allocate marketing, operations, team, and tech budgets in Decision Arena and run Turn 1.',
    whyItMatters: 'Your first simulation turn proves how pricing, demand, and operational capacity drive real cash flow.',
    prerequisites: ['startup_intro'],
    completionEvidence: 'At least 1 persisted decision in PostgreSQL (unlocks Mission 1 verification).',
    routeForSession: (sid) => (sid ? `/sessions/${sid}/decision-arena` : '/tutorial'),
    primaryActionLabel: 'Open Decision Arena',
    nextStageId: 'marketing_campaign',
    helpText: 'Start with a balanced allocation so demand does not overwhelm your operational capacity.',
  },
  {
    id: 'marketing_campaign',
    order: 4,
    title: 'Launch a Marketing Arena Campaign',
    shortTitle: 'Marketing Arena',
    description: 'Target a customer segment, split a ₹1,00,000 campaign budget across channels, and inspect real CAC & ROI.',
    whyItMatters: 'Marketing grows customers, but Operations must have enough capacity to fulfil every order.',
    prerequisites: ['first_decision'],
    completionEvidence: 'At least 1 launched campaign persisted in campaign_execution_results.',
    routeForSession: (sid) => (sid ? `/sessions/${sid}/marketing-arena` : '/tutorial'),
    primaryActionLabel: 'Open Marketing Arena',
    nextStageId: 'concept_connection',
    helpText: 'Always run Validate Budget first to preview estimated reach, clicks, and CAC before launching.',
  },
  {
    id: 'concept_connection',
    order: 5,
    title: 'Connect Business Concepts',
    shortTitle: 'Concept Map',
    description: 'Map causal links (e.g., Customer Acquisition → Delivery Capacity) and receive grounded AI feedback.',
    whyItMatters: 'Great founders see second-order effects across Finance, Marketing, Operations, HR, and Tech.',
    prerequisites: ['first_decision'],
    completionEvidence: 'Persisted Concept Connector evaluation in agent_interactions.',
    routeForSession: (sid) => (sid ? `/sessions/${sid}/connect-the-dots` : '/tutorial'),
    primaryActionLabel: 'Open Concept Connector',
    nextStageId: 'boardroom_crisis',
    helpText: 'Explain both the cause and the operational or financial consequence in your own words.',
  },
  {
    id: 'boardroom_crisis',
    order: 6,
    title: 'Resolve a Boardroom Crisis',
    shortTitle: 'Boardroom Crisis',
    description: 'Review metric-triggered crisis reports and all 5 executive perspectives before choosing a recovery plan.',
    whyItMatters: 'Real startups face cash crunches, capacity bottlenecks, and burnout—decisive leadership matters.',
    prerequisites: ['first_decision'],
    completionEvidence: 'Persisted crisis response with before-and-after state consequences.',
    routeForSession: (sid) => (sid ? `/sessions/${sid}/boardroom-crisis` : '/tutorial'),
    primaryActionLabel: 'Enter Boardroom',
    nextStageId: 'ai_mentor_reflection',
    helpText: 'Compare CFO, COO, CMO, HR, and Tech perspectives before committing capital to a response.',
  },
  {
    id: 'ai_mentor_reflection',
    order: 7,
    title: 'Consult AI Mentor & Reflect on Outcomes',
    shortTitle: 'Mentor & Reflection',
    description: 'Ask the Socratic Business Mentor about trade-offs and submit a rubric-evaluated learning reflection.',
    whyItMatters: 'Even a tough business turn becomes high-value learning when you reflect on cause and effect.',
    prerequisites: ['first_decision'],
    completionEvidence: 'Persisted learner reflection or Learning Evaluator rubric score.',
    routeForSession: (sid) => (sid ? `/sessions/${sid}/reflections` : '/tutorial'),
    primaryActionLabel: 'Reflect & Evaluate',
    nextStageId: 'create_own_startup',
    helpText: 'Write genuine reflections covering what you expected vs. what actually happened.',
  },
  {
    id: 'create_own_startup',
    order: 8,
    title: 'Build & Operate Your Own Startup',
    shortTitle: 'Your Startup',
    description: 'Bring your own idea in SaaS, FinTech, EdTech, E-commerce, AgriTech, or any custom industry.',
    whyItMatters: 'Apply everything you learned in QuickBite to build and run your own independent venture.',
    prerequisites: ['choose_journey'],
    completionEvidence: 'Approve and launch an independent startup in Startup Idea Studio.',
    routeForSession: () => '/startup-studio',
    primaryActionLabel: 'Launch Startup Studio',
    nextStageId: null,
    helpText: 'Review and customize every AI-generated business model assumption before approving launch.',
  },
];

export interface PlayerProgressionSummary {
  xp: number;
  level: number;
  xpInLevel: number;
  xpPerLevel: number;
  levelTitle: string;
  badges: Array<{ id: string; label: string; earned: boolean; description: string }>;
  completedStageIds: GuidedStageId[];
  nextStage: GuidedStageConfig;
  completionPercent: number;
}

/**
 * Derive transparent XP, level, earned badges, and the single next recommended task
 * strictly from real backend-persisted learner progress and session records.
 */
export function computePlayerProgression(
  progress: LearnerProgressDashboard | undefined,
  sessions: GameSessionSummary[],
): PlayerProgressionSummary {
  const totalSessions = progress?.total_sessions_started ?? sessions.length;
  const completedSessions = progress?.sessions_completed ?? sessions.filter((s) => s.status === 'completed').length;
  const totalEvaluations = progress?.total_evaluations ?? 0;
  const completedMissions = progress?.missions_completed ?? 0;
  const maxTurn = sessions.reduce((acc, s) => Math.max(acc, s.current_turn), 0);

  // Transparent deterministic XP strictly from persisted backend milestones (no duplicate grants)
  const xp =
    totalSessions * 50 +
    Math.max(0, maxTurn - 1) * 75 +
    completedMissions * 150 +
    totalEvaluations * 100 +
    completedSessions * 200;

  const xpPerLevel = 250;
  const level = Math.floor(xp / xpPerLevel) + 1;
  const xpInLevel = xp % xpPerLevel;
  const levelTitles = [
    'Aspiring Founder',
    'Seed Operator',
    'Growth Strategist',
    'Venture Architect',
    'Scale-Up CEO',
    'Startup Legend',
  ];
  const levelTitle = levelTitles[Math.min(level - 1, levelTitles.length - 1)]!;

  const completedStageIds: GuidedStageId[] = [];
  if (totalSessions >= 1) {
    completedStageIds.push('choose_journey', 'startup_intro');
  }
  if (maxTurn >= 2) {
    completedStageIds.push('first_decision');
  }
  if (completedMissions >= 2) {
    completedStageIds.push('marketing_campaign');
  }
  if (totalEvaluations >= 1) {
    completedStageIds.push('concept_connection', 'ai_mentor_reflection');
  }
  if (completedMissions >= 3) {
    completedStageIds.push('boardroom_crisis');
  }
  if (sessions.some((s) => Boolean(s.startup_id))) {
    completedStageIds.push('create_own_startup');
  }

  const nextStage =
    GUIDED_JOURNEY_STAGES.find((stage) => !completedStageIds.includes(stage.id)) ??
    GUIDED_JOURNEY_STAGES[GUIDED_JOURNEY_STAGES.length - 1]!;

  const badges = [
    {
      id: 'first_venture',
      label: 'First Venture Launched',
      earned: totalSessions >= 1,
      description: 'Initialized your first persisted startup simulation.',
    },
    {
      id: 'decision_maker',
      label: 'Turn 1 Executive',
      earned: maxTurn >= 2,
      description: 'Executed a deterministic business turn in Decision Arena.',
    },
    {
      id: 'mission_verified',
      label: 'Evidence-Verified',
      earned: completedMissions >= 1,
      description: 'Completed a backend PostgreSQL-verified mission.',
    },
    {
      id: 'reflective_founder',
      label: 'Reflective Founder',
      earned: totalEvaluations >= 1,
      description: 'Completed a rubric-based Learning Evaluator assessment.',
    },
    {
      id: 'custom_founder',
      label: 'Original Builder',
      earned: sessions.some((s) => Boolean(s.startup_id)),
      description: 'Created and launched your own custom startup.',
    },
  ];

  const completionPercent = Math.round((completedStageIds.length / GUIDED_JOURNEY_STAGES.length) * 100);

  return {
    xp,
    level,
    xpInLevel,
    xpPerLevel,
    levelTitle,
    badges,
    completedStageIds,
    nextStage,
    completionPercent,
  };
}
