import { useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Flag,
  Layers,
  Lock,
  Megaphone,
  MessageSquare,
  Network,
  PlayCircle,
  Sliders,
  Trophy,
  Wallet,
} from 'lucide-react';
import { scenarioApi, sessionApi } from '../api/services';
import { IsometricScene, type SceneBuilding } from '../components/3d/IsometricScene';
import {
  Badge,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  InfoCallout,
  LoadingBlock,
  MetricTile,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatDateTime, formatINR, formatLabel, formatPercent, toNumber } from '../lib/format';

export function StartupHubPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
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

  const session = sessionQuery.data;
  const scenario = scenarioQuery.data;
  const state = session?.business_state;

  const buildings: SceneBuilding[] = useMemo(() => {
    if (!state || !sessionId) return [];
    const cash = toNumber(state.cash_balance);
    const rep = toNumber(state.brand_reputation);
    const morale = toNumber(state.team_morale);

    return [
      {
        id: 'hq',
        name: `${session?.startup_name || 'QuickBite'} HQ`,
        department: 'Strategy & Decisions',
        subtitle: 'Open Decision Arena to execute your next business turn',
        metricLabel: 'Current Turn',
        metricValue: `Turn ${state.turn_number}`,
        color: '#087F80',
        status: 'healthy',
        position: [0, 0, 0],
        size: [2.2, 3.0, 2.2],
        route: `/sessions/${sessionId}/decision-arena`,
      },
      {
        id: 'marketing',
        name: 'Marketing Arena',
        department: 'Marketing',
        subtitle: 'Plan & launch ₹1,00,000 multi-channel campaigns',
        metricLabel: 'Active Customers',
        metricValue: `${state.active_customers} (CAC ${formatINR(state.customer_acquisition_cost)})`,
        color: '#12B8AE',
        status: 'healthy',
        position: [-3.4, 0, -1.6],
        size: [1.8, 2.1, 1.8],
        route: `/sessions/${sessionId}/marketing-arena`,
      },
      {
        id: 'finance',
        name: 'Finance Control',
        department: 'Finance',
        subtitle: 'Inspect cash runway, revenue, expenses & break-even',
        metricLabel: 'Cash Balance',
        metricValue: formatINR(state.cash_balance),
        color: '#087F80',
        status: cash < 100000 ? 'critical' : cash < 200000 ? 'warning' : 'healthy',
        position: [3.4, 0, -1.5],
        size: [1.8, 2.3, 1.8],
        route: `/sessions/${sessionId}/finance`,
      },
      {
        id: 'operations',
        name: 'Operations & Delivery',
        department: 'Operations',
        subtitle: 'Monitor fleet capacity, orders & fulfilment rate',
        metricLabel: 'Delivery Capacity',
        metricValue: `${state.operational_capacity} orders (${state.total_orders} fulfilled)`,
        color: '#087F80',
        status: rep < 55 ? 'warning' : 'healthy',
        position: [-3.2, 0, 2.4],
        size: [2.0, 1.8, 1.8],
        route: `/sessions/${sessionId}/decision-arena`,
      },
      {
        id: 'hr',
        name: 'Boardroom & People',
        department: 'HR & Executive Crisis',
        subtitle: 'Team morale & executive boardroom crisis response',
        metricLabel: 'Team Morale',
        metricValue: `${formatPercent(state.team_morale, '/100')}`,
        color: '#F43F5E',
        status: morale < 55 ? 'critical' : morale < 70 ? 'warning' : 'healthy',
        position: [3.2, 0, 2.4],
        size: [1.7, 1.9, 1.7],
        route: `/sessions/${sessionId}/boardroom-crisis`,
      },
      {
        id: 'technology',
        name: 'Tech & AI Pavilion',
        department: 'Technology & AI',
        subtitle: 'Consult the live Gemini Socratic Business Mentor',
        metricLabel: 'Brand Reputation',
        metricValue: `${formatPercent(state.brand_reputation, '/100')}`,
        color: '#12B8AE',
        status: 'healthy',
        position: [0, 0, -3.7],
        size: [1.9, 2.5, 1.7],
        route: `/sessions/${sessionId}/mentor`,
      },
    ];
  }, [sessionId, state]);

  if (sessionQuery.isLoading || scenarioQuery.isLoading || missionsQuery.isLoading) {
    return <LoadingBlock label="Loading Interactive 3D QuickBite Startup Hub..." />;
  }

  const err = sessionQuery.error || scenarioQuery.error || missionsQuery.error;
  if (err || !session || !scenario || !state) {
    return <ErrorBanner error={err} onRetry={() => void sessionQuery.refetch()} />;
  }

  const missions = missionsQuery.data ?? [];
  const decisions = decisionsQuery.data ?? [];
  const completedMissions = missions.filter((m) => m.status === 'completed').length;
  const cashDelta = toNumber(state.cash_balance) - toNumber(scenario.initial_capital);

  const workspaces = [
    { to: `/sessions/${sessionId}/connect-the-dots`, title: 'Connect the Dots', desc: 'Interactive concept graph + Gemini Concept Connector.', icon: Network, tag: 'M1' },
    { to: `/sessions/${sessionId}/decision-arena`, title: 'Decision Arena + AI', desc: 'Deterministic turn simulation + live Socratic Mentor.', icon: Sliders, tag: 'Simulation' },
    { to: `/sessions/${sessionId}/marketing-arena`, title: 'Marketing Arena', desc: '₹1,00,000 campaign planner, draft editor & launch.', icon: Megaphone, tag: 'M2' },
    { to: `/sessions/${sessionId}/finance`, title: 'Finance Control', desc: 'Cash flow, expenses, snapshots & Decimal break-even.', icon: Wallet, tag: 'Finance' },
    { to: `/sessions/${sessionId}/boardroom-crisis`, title: 'Boardroom Crisis', desc: '5 Executive Perspectives & crisis response options.', icon: AlertTriangle, tag: 'M3' },
    { to: `/sessions/${sessionId}/frameworks`, title: 'Theory to Reality', desc: 'SWOT, Customer Segmentation & Break-Even.', icon: Layers, tag: 'Frameworks' },
    { to: `/sessions/${sessionId}/mentor`, title: 'Business Mentor AI', desc: 'Dedicated live Gemini Socratic coaching workspace.', icon: MessageSquare, tag: 'Gemini AI' },
    { to: `/sessions/${sessionId}/reflections`, title: 'Reflections & Eval', desc: '6-field reflections + 5-criterion rubric evaluator.', icon: BookOpen, tag: 'M4' },
  ];

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-col justify-between gap-4 border-b border-[#C9E4DE] pb-5 sm:flex-row sm:items-end">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="indigo">Session #{session.session_number}</Badge>
            <Badge variant="teal">Turn {session.current_turn}</Badge>
            <Badge variant="emerald">Persisted Simulation Metrics</Badge>
          </div>
          <h1 className="mt-2 text-2xl font-bold text-[#172C2B] sm:text-3xl">
            {scenario.title} — Interactive 3D Startup Hub
          </h1>
          <p className="mt-1 text-sm text-[#6F8582]">
            Rotate, zoom, hover, and click any department building below to inspect real-time metrics and enter its workspace.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link to={`/sessions/${sessionId}/missions`}>
            <GlowButton variant="secondary" className="text-xs">
              <Flag className="h-3.5 w-3.5" />
              <span>Mission Map</span>
            </GlowButton>
          </Link>
          <Link to={`/sessions/${sessionId}/results`}>
            <GlowButton variant="primary" className="text-xs">
              <Trophy className="h-3.5 w-3.5" />
              <span>Results &amp; Replay</span>
            </GlowButton>
          </Link>
        </div>
      </div>

      {/* Interactive 3D Miniature Startup Campus */}
      <IsometricScene
        buildings={buildings}
        industryCode={session?.industry_code || 'foodtech'}
        height={400}
        title={`${session?.startup_name || 'QuickBite Bengaluru'} Miniature Campus · Turn ${state.turn_number} · Click Building to Open Workspace`}
        onSelectBuilding={(b) => {
          if (b.route) navigate(b.route);
        }}
      />

      {/* Persisted Financial & Operational KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricTile
          label="Cash Balance"
          value={formatINR(state.cash_balance)}
          subtext={`Seed: ${formatINR(scenario.initial_capital)} (${cashDelta >= 0 ? '+' : ''}${formatINR(cashDelta)})`}
          tone={toNumber(state.cash_balance) < 100000 ? 'danger' : 'positive'}
        />
        <MetricTile
          label="Cumulative Revenue"
          value={formatINR(state.cumulative_revenue)}
          subtext={`Expenses: ${formatINR(state.cumulative_expenses)}`}
        />
        <MetricTile
          label="Customers & Capacity"
          value={`${state.active_customers} active`}
          subtext={`${state.total_orders} orders · Capacity ${state.operational_capacity}`}
        />
        <MetricTile
          label="Reputation & Morale"
          value={formatPercent(state.brand_reputation, '/100')}
          subtext={`Retention: ${formatPercent(state.customer_retention_rate)} · Morale: ${formatPercent(state.team_morale, '/100')}`}
          tone={toNumber(state.brand_reputation) < 55 ? 'warning' : 'default'}
        />
      </div>

      <InfoCallout title="Persisted Simulation Facts vs. AI Guidance">
        All KPIs above and building status beacons in the 3D scene reflect deterministic PostgreSQL records for Session #{session.session_number}.
      </InfoCallout>

      {/* Mission Progression Strip */}
      <GlassPanel className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-[#172C2B]">Mission Progression</h2>
            <p className="text-xs text-[#6F8582]">
              {completedMissions} of {missions.length} completed · Verified strictly against PostgreSQL activity evidence.
            </p>
          </div>
          <Link to={`/sessions/${sessionId}/missions`} className="text-xs font-semibold text-[#087F80] hover:underline">
            Full Mission Map →
          </Link>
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
                  ? 'border-[#12B8AE]/45 bg-[#DDF8F2]'
                  : m.status === 'in_progress'
                    ? 'border-[#12B8AE]/45 bg-[#DDF8F2]'
                    : 'border-[#C9E4DE] bg-[#FFFFFF] opacity-75'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-[11px] font-semibold text-[#6F8582]">
                    Mission {m.sequence_order} · {m.code}
                  </p>
                  <h3 className="mt-0.5 text-sm font-bold text-[#172C2B]">{m.title}</h3>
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
              <p className="mt-2 text-xs text-[#6F8582]">{m.description}</p>
              {m.status === 'in_progress' ? (
                <div className="mt-3">
                  <GlowButton
                    type="button"
                    disabled={completeMissionMutation.isPending}
                    onClick={() => {
                      setMissionBanner(null);
                      completeMissionMutation.mutate(m.mission_id);
                    }}
                    className="px-3 py-1.5 text-xs"
                  >
                    {completeMissionMutation.isPending ? 'Verifying...' : 'Verify & Complete Mission'}
                  </GlowButton>
                </div>
              ) : null}
              {m.completed_at ? (
                <p className="mt-2 text-[11px] text-[#087F80]">
                  Completed {formatDateTime(m.completed_at)}
                </p>
              ) : null}
            </div>
          ))}
        </div>
      </GlassPanel>

      {/* Workspaces Launcher + Recent Decisions */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="grid gap-3 sm:grid-cols-2 lg:col-span-8">
          {workspaces.map(({ to, title, desc, icon: Icon, tag }) => (
            <Link
              key={to}
              to={to}
              className="vv-glass group flex flex-col justify-between rounded-2xl p-4 transition-all hover:border-[#12B8AE]/45"
            >
              <div>
                <div className="flex items-center justify-between">
                  <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#DDF8F2] text-[#087F80] group-hover:bg-[#087F80] group-hover:text-[#073B3A] font-bold transition-colors">
                    <Icon className="h-4 w-4" />
                  </div>
                  <Badge variant="slate">{tag}</Badge>
                </div>
                <h3 className="mt-3 text-sm font-bold text-[#172C2B]">{title}</h3>
                <p className="mt-1 text-xs text-[#6F8582]">{desc}</p>
              </div>
              <div className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-[#087F80]">
                <span>Open workspace</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </div>
            </Link>
          ))}
        </div>

        <GlassPanel className="p-5 lg:col-span-4">
          <h2 className="text-base font-semibold text-[#172C2B]">Recent Decisions ({decisions.length})</h2>
          <div className="mt-3 space-y-2.5">
            {decisions.length === 0 ? (
              <p className="text-xs text-[#6F8582]">
                No decisions executed yet. Open Decision Arena or Marketing Arena to begin.
              </p>
            ) : (
              decisions.slice(-5).reverse().map((d) => (
                <div key={d.id} className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-3">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-bold text-[#172C2B]">Turn {d.turn_number}</span>
                    <Badge variant="slate">{formatLabel(d.decision_type)}</Badge>
                  </div>
                  <p className="mt-1 text-xs text-[#172C2B]">{d.summary}</p>
                  <p className="mt-1 text-[11px] text-[#6F8582]">
                    Impact: {formatINR(d.financial_impact)}
                  </p>
                </div>
              ))
            )}
          </div>
        </GlassPanel>
      </div>
    </div>
  );
}
