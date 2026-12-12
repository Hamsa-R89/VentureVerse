import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Building2,
  CheckCircle2,
  Layers,
  Lock,
  Megaphone,
  MessageSquare,
  Network,
  PlayCircle,
  Sliders,
  Trophy,
} from 'lucide-react';
import { scenarioApi, sessionApi } from '../api/services';
import {
  Badge,
  Card,
  ErrorBanner,
  InfoCallout,
  LoadingBlock,
  MetricTile,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatDateTime, formatINR, formatLabel, formatPercent, toNumber } from '../lib/format';

export function StartupHubPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();
  const [missionBanner, setMissionBanner] = useState<string | null>(null);

  const sessionQuery = useQuery({
    queryKey: ['session', sessionId],
    queryFn: () => sessionApi.get(sessionId!),
    enabled: Boolean(sessionId),
  });

  const scenarioSlug = sessionQuery.data?.scenario_slug || 'quickbite-bengaluru';

  const scenarioQuery = useQuery({
    queryKey: ['scenario', scenarioSlug],
    queryFn: () => scenarioApi.getScenario(scenarioSlug),
    enabled: Boolean(scenarioSlug),
  });

  const missionsQuery = useQuery({
    queryKey: ['missions', sessionId],
    queryFn: () => sessionApi.listMissions(sessionId!),
    enabled: Boolean(sessionId),
  });

  const decisionsQuery = useQuery({
    queryKey: ['decisions', sessionId],
    queryFn: () => sessionApi.listDecisions(sessionId!),
    enabled: Boolean(sessionId),
  });

  const completeMissionMutation = useMutation({
    mutationFn: (missionId: string) => sessionApi.completeMission(sessionId!, missionId),
    onSuccess: async (res) => {
      setMissionBanner(
        res.next_mission
          ? `Mission "${res.completed_mission.title}" verified and completed! Unlocked "${res.next_mission.title}".`
          : `Mission "${res.completed_mission.title}" verified and completed!`,
      );
      await queryClient.invalidateQueries({ queryKey: ['missions', sessionId] });
      await queryClient.invalidateQueries({ queryKey: ['session', sessionId] });
    },
  });

  if (sessionQuery.isLoading || scenarioQuery.isLoading || missionsQuery.isLoading) {
    return <LoadingBlock label="Loading QuickBite Startup Hub..." />;
  }

  const err = sessionQuery.error || scenarioQuery.error || missionsQuery.error;
  if (err) {
    return <ErrorBanner error={err} onRetry={() => void sessionQuery.refetch()} />;
  }

  const session = sessionQuery.data!;
  const scenario = scenarioQuery.data!;
  const state = session.business_state!;
  const missions = missionsQuery.data ?? [];
  const decisions = decisionsQuery.data ?? [];

  const completedMissions = missions.filter((m) => m.status === 'completed').length;
  const activeMission = missions.find((m) => m.status === 'in_progress') ?? null;
  const cashDelta = toNumber(state.cash_balance) - toNumber(scenario.initial_capital);

  const workspaces = [
    {
      to: `/sessions/${sessionId}/connect-the-dots`,
      title: 'Connect the Dots',
      desc: 'Explore the React Flow concept graph and get Gemini Concept Connector feedback.',
      icon: Network,
      tag: 'M1 · Concept Map',
    },
    {
      to: `/sessions/${sessionId}/decision-arena`,
      title: 'Decision Arena',
      desc: 'Allocate capital, set pricing, and observe deterministic simulation consequences.',
      icon: Sliders,
      tag: 'Deterministic Engine',
    },
    {
      to: `/sessions/${sessionId}/marketing-arena`,
      title: 'Marketing Arena',
      desc: 'Plan and launch a ₹1,00,000 multi-channel campaign integrated with QuickBite demand.',
      icon: Megaphone,
      tag: 'M2 · Marketing',
    },
    {
      to: `/sessions/${sessionId}/boardroom-crisis`,
      title: 'Boardroom Crisis',
      desc: 'Review executive perspectives and respond to crises triggered by your business state.',
      icon: AlertTriangle,
      tag: 'M3 · Crisis',
    },
    {
      to: `/sessions/${sessionId}/frameworks`,
      title: 'Theory to Reality',
      desc: 'Apply SWOT, Customer Segmentation, and Break-Even analysis to QuickBite.',
      icon: Layers,
      tag: 'Frameworks',
    },
    {
      to: `/sessions/${sessionId}/mentor`,
      title: 'Business Mentor AI',
      desc: 'Ask the Socratic Gemini mentor for trade-off hints grounded in your actual metrics.',
      icon: MessageSquare,
      tag: 'Live Gemini AI',
    },
    {
      to: `/sessions/${sessionId}/reflections`,
      title: 'Reflections & Evaluation',
      desc: 'Submit structured reflections and earn 5-criterion rubric feedback.',
      icon: BookOpen,
      tag: 'M4 · Evaluation',
    },
    {
      to: `/sessions/${sessionId}/results`,
      title: 'Results & Analytics',
      desc: 'Inspect full turn snapshots, complete the session, or replay & compare strategies.',
      icon: Trophy,
      tag: 'Analytics',
    },
  ];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 border-b border-slate-200 pb-5 sm:flex-row sm:items-end">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="indigo">Session #{session.session_number}</Badge>
            <Badge variant={session.status === 'completed' ? 'emerald' : 'slate'}>
              {formatLabel(session.status)} · Turn {session.current_turn}
            </Badge>
            <Badge variant="emerald">Persisted Simulation Metrics</Badge>
          </div>
          <h1 className="mt-2 text-2xl font-bold text-slate-900">{scenario.title} — Startup Hub</h1>
          <p className="mt-1 text-sm text-slate-600">{scenario.description}</p>
        </div>
        <Link
          to={`/sessions/${sessionId}/results`}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
        >
          <Trophy className="h-4 w-4" />
          <span>View Results</span>
        </Link>
      </div>

      {/* Key Persisted Metrics */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricTile
          label="Cash Balance"
          value={formatINR(state.cash_balance)}
          subtext={`Starting capital: ${formatINR(scenario.initial_capital)} (${cashDelta >= 0 ? '+' : ''}${formatINR(cashDelta)})`}
          tone={toNumber(state.cash_balance) < 100000 ? 'danger' : 'positive'}
        />
        <MetricTile
          label="Cumulative Revenue"
          value={formatINR(state.cumulative_revenue)}
          subtext={`Expenses: ${formatINR(state.cumulative_expenses)}`}
        />
        <MetricTile
          label="Customers & Orders"
          value={`${state.active_customers} active`}
          subtext={`${state.total_orders} orders · Capacity ${state.operational_capacity}`}
        />
        <MetricTile
          label="Reputation & Retention"
          value={formatPercent(state.brand_reputation, '/100')}
          subtext={`Retention: ${formatPercent(state.customer_retention_rate)} · Morale: ${formatPercent(state.team_morale, '/100')}`}
          tone={toNumber(state.brand_reputation) < 55 ? 'warning' : 'default'}
        />
      </div>

      <InfoCallout title="Persisted Simulation Facts vs. Educational Guidance">
        All financial and operational numbers above are deterministic records stored in PostgreSQL for
        Session #{session.session_number}. AI coaching in the Business Mentor workspace is clearly
        separated from authoritative simulation outcomes.
      </InfoCallout>

      {/* Mission Progression */}
      <Card className="p-6">
        <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Mission Progression</h2>
            <p className="text-sm text-slate-600">
              {completedMissions} of {missions.length} missions completed. Missions unlock strictly when backend evidence requirements are met.
            </p>
          </div>
          {activeMission ? (
            <Badge variant="indigo">Current: {activeMission.title}</Badge>
          ) : (
            <Badge variant="emerald">All missions completed</Badge>
          )}
        </div>

        {missionBanner ? (
          <div className="mt-4">
            <SuccessBanner message={missionBanner} />
          </div>
        ) : null}
        {completeMissionMutation.error ? (
          <div className="mt-4">
            <ErrorBanner error={completeMissionMutation.error} title="Mission objective not yet satisfied" />
          </div>
        ) : null}

        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {missions.map((m) => (
            <div
              key={m.progress_id}
              className={`rounded-xl border p-4 ${
                m.status === 'completed'
                  ? 'border-emerald-200 bg-emerald-50/40'
                  : m.status === 'in_progress'
                    ? 'border-indigo-200 bg-indigo-50/40'
                    : 'border-slate-200 bg-slate-50/60 opacity-80'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-xs font-semibold text-slate-500">
                    Mission {m.sequence_order} · {m.code}
                  </p>
                  <h3 className="mt-0.5 text-sm font-bold text-slate-900">{m.title}</h3>
                </div>
                {m.status === 'completed' ? (
                  <Badge variant="emerald">
                    <CheckCircle2 className="h-3 w-3" />
                    <span>Completed</span>
                  </Badge>
                ) : m.status === 'in_progress' ? (
                  <Badge variant="indigo">
                    <PlayCircle className="h-3 w-3" />
                    <span>In Progress</span>
                  </Badge>
                ) : (
                  <Badge variant="slate">
                    <Lock className="h-3 w-3" />
                    <span>Locked</span>
                  </Badge>
                )}
              </div>
              <p className="mt-2 text-xs text-slate-600">{m.description}</p>
              {m.status === 'in_progress' ? (
                <div className="mt-3 flex items-center justify-between gap-2">
                  <button
                    type="button"
                    disabled={completeMissionMutation.isPending}
                    onClick={() => {
                      setMissionBanner(null);
                      completeMissionMutation.mutate(m.mission_id);
                    }}
                    className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
                  >
                    {completeMissionMutation.isPending ? 'Verifying evidence...' : 'Verify & Complete Mission'}
                  </button>
                </div>
              ) : null}
              {m.completed_at ? (
                <p className="mt-2 text-[11px] text-emerald-700">
                  Completed {formatDateTime(m.completed_at)}
                </p>
              ) : null}
            </div>
          ))}
        </div>
      </Card>

      {/* Workspaces Grid */}
      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-slate-900">Simulation Workspaces</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {workspaces.map(({ to, title, desc, icon: Icon, tag }) => (
            <Link
              key={to}
              to={to}
              className="group flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 transition-all hover:border-indigo-300 hover:shadow-sm"
            >
              <div>
                <div className="flex items-center justify-between">
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 group-hover:bg-indigo-600 group-hover:text-white transition-colors">
                    <Icon className="h-4 w-4" />
                  </div>
                  <span className="text-[11px] font-medium text-slate-500">{tag}</span>
                </div>
                <h3 className="mt-3 text-sm font-bold text-slate-900">{title}</h3>
                <p className="mt-1 text-xs text-slate-600">{desc}</p>
              </div>
              <div className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-indigo-600">
                <span>Open workspace</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* 5 Business Departments & Recent Activity */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-6 lg:col-span-2">
          <div className="mb-4 flex items-center gap-2">
            <Building2 className="h-5 w-5 text-indigo-600" />
            <h2 className="text-lg font-semibold text-slate-900">QuickBite Departments</h2>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {scenario.departments.map((dept) => (
              <div key={dept.id} className="rounded-lg border border-slate-200 p-3.5">
                <p className="text-sm font-bold text-slate-900">{dept.name}</p>
                <p className="mt-1 text-xs text-slate-600">{dept.description}</p>
                <div className="mt-2 flex flex-wrap gap-1">
                  {dept.kpis_owned.slice(0, 3).map((kpi) => (
                    <span key={kpi} className="rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-700">
                      {kpi}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-6">
          <h2 className="text-lg font-semibold text-slate-900">Recent Decisions</h2>
          <div className="mt-3 space-y-3">
            {decisions.length === 0 ? (
              <p className="text-sm text-slate-500">
                No decisions executed yet. Open the Decision Arena or Marketing Arena to make your first move.
              </p>
            ) : (
              decisions.slice(-5).reverse().map((d) => (
                <div key={d.id} className="rounded-lg border border-slate-200 p-3">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-900">Turn {d.turn_number}</span>
                    <Badge variant="slate">{formatLabel(d.decision_type)}</Badge>
                  </div>
                  <p className="mt-1 text-xs text-slate-700">{d.summary}</p>
                  <p className="mt-1 text-[11px] font-medium text-slate-500">
                    Impact: {formatINR(d.financial_impact)}
                  </p>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
