import { Link, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ArrowRight, Play, Rocket, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { learnerApi, sessionApi } from '../api/services';
import { computePlayerProgression } from '../lib/guidedJourney';
import { IsometricScene, type SceneBuilding } from '../components/3d/IsometricScene';
import { AICharacterCard } from '../components/ai/AICharacterCard';
import {
  AnimatedProgressBar,
  Badge,
  ChartPanel,
  EmptyState,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  LoadingBlock,
  MetricTile,
} from '../components/ui/Primitives';
import { formatDateTime, formatLabel, formatPercent, toNumber } from '../lib/format';

export function DashboardPage() {
  const { user, profile } = useAuth();
  const navigate = useNavigate();

  const progressQuery = useQuery({
    queryKey: ['learner-progress'],
    queryFn: () => learnerApi.getProgress(),
  });

  const sessionsQuery = useQuery({
    queryKey: ['sessions'],
    queryFn: () => sessionApi.list(),
  });

  if (progressQuery.isLoading || sessionsQuery.isLoading) {
    return <LoadingBlock label="Loading your VentureVerse Command Dashboard..." />;
  }

  const err = progressQuery.error || sessionsQuery.error;
  if (err) {
    return <ErrorBanner error={err} onRetry={() => void progressQuery.refetch()} />;
  }

  const progress = progressQuery.data!;
  const sessions = sessionsQuery.data ?? [];
  const activeSession = sessions.find((s) => s.status !== 'completed') ?? sessions[0] ?? null;
  const playerProg = computePlayerProgression(progress, sessions);
  const nextTaskRoute = playerProg.nextStage.routeForSession(activeSession?.id ?? null);

  const selectedJourney =
    typeof profile?.metadata_json?.selected_journey === 'string'
      ? formatLabel(profile.metadata_json.selected_journey)
      : 'Connect the Dots';

  const trendData = progress.learning_trends.map((pt, idx) => ({
    label: `Eval ${idx + 1}`,
    score: toNumber(pt.score),
  }));

  function handleBuildingClick(b: SceneBuilding) {
    if (!activeSession) {
      navigate('/startup-setup');
      return;
    }
    const routeMap: Record<string, string> = {
      hq: `/sessions/${activeSession.id}/hub`,
      marketing: `/sessions/${activeSession.id}/marketing-arena`,
      finance: `/sessions/${activeSession.id}/finance`,
      operations: `/sessions/${activeSession.id}/decision-arena`,
      hr: `/sessions/${activeSession.id}/boardroom-crisis`,
      technology: `/sessions/${activeSession.id}/mentor`,
      boardroom: `/sessions/${activeSession.id}/boardroom-crisis`,
      strategy: `/sessions/${activeSession.id}/connect-the-dots`,
      analytics: '/progress',
      workspace: `/sessions/${activeSession.id}/missions`,
    };
    navigate(routeMap[b.id] || `/sessions/${activeSession.id}/hub`);
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      {/* One Prominent Next Task Banner */}
      <GlassPanel className="vv-quest-card flex flex-col justify-between gap-4 rounded-2xl p-5 sm:flex-row sm:items-center">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="vv-gold-badge rounded-full px-2.5 py-0.5 text-[11px] font-bold">
              Level {playerProg.level} · {playerProg.levelTitle} ({playerProg.xp} XP)
            </span>
            <Badge variant="teal">Your Next Task</Badge>
          </div>
          <h2 className="text-base font-bold text-[#172C2B] sm:text-lg">
            Your next task: {playerProg.nextStage.title}
          </h2>
          <p className="text-xs text-[#172C2B]">{playerProg.nextStage.whyItMatters}</p>
        </div>
        <Link to={nextTaskRoute} className="shrink-0">
          <GlowButton>
            <span>{playerProg.nextStage.primaryActionLabel}</span>
            <ArrowRight className="h-4 w-4" />
          </GlowButton>
        </Link>
      </GlassPanel>

      {/* Top Welcome Banner */}
      <GlassPanel elevated className="flex flex-col justify-between gap-4 p-6 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="indigo">
              <Sparkles className="h-3.5 w-3.5" />
              <span>Student Command Center</span>
            </Badge>
            <Badge variant="teal">Journey: {selectedJourney}</Badge>
          </div>
          <h1 className="mt-2 text-2xl font-bold text-[#172C2B] sm:text-3xl">
            Welcome back, {user?.full_name}
          </h1>
          <p className="mt-1 text-sm text-[#6F8582]">
            {activeSession
              ? `Active Startup: ${activeSession.startup_name || 'QuickBite Bengaluru'} (Session #${activeSession.session_number} · Turn ${activeSession.current_turn})`
              : 'Choose QuickBite Bengaluru Tutorial or create your own startup in Startup Idea Studio.'}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link to={nextTaskRoute}>
            <GlowButton variant="primary">
              <Play className="h-4 w-4" />
              <span>Continue Journey</span>
            </GlowButton>
          </Link>
          <Link to="/choose-journey">
            <GlowButton variant="secondary">
              <Rocket className="h-4 w-4" />
              <span>Choose Journey</span>
            </GlowButton>
          </Link>
        </div>
      </GlassPanel>

      {/* Persisted KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricTile
          label="Mission Completion"
          value={`${progress.missions_completed} / ${progress.total_missions_tracked}`}
          subtext={`Rate: ${formatPercent(progress.mission_completion_rate)}`}
          tone="positive"
        />
        <MetricTile
          label="Average Learning Score"
          value={
            progress.average_evaluation_score !== null
              ? `${progress.average_evaluation_score}/100`
              : 'Unassessed'
          }
          subtext={`${progress.total_evaluations} persisted evaluation(s)`}
        />
        <MetricTile
          label="Startup Sessions"
          value={`${progress.total_sessions_started} started`}
          subtext={`${progress.sessions_completed} completed`}
        />
        <MetricTile
          label="Concepts Evaluated"
          value={`${progress.concept_mastery.length}`}
          subtext="Tracked across latest evaluations"
        />
      </div>

      {/* Miniature 3D Interactive Startup Hub + AI Recommendation */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <IsometricScene
            height={340}
            compact
            industryCode={activeSession?.industry_code || 'foodtech'}
            title={`Interactive Miniature ${activeSession?.startup_name || 'QuickBite'} Campus — Click Any Building to Enter`}
            onSelectBuilding={handleBuildingClick}
          />
        </div>

        <div className="flex flex-col justify-between gap-4 lg:col-span-5">
          <AICharacterCard
            agent="business_mentor"
            status="ready"
            message={
              activeSession
                ? `Your QuickBite Session #${activeSession.session_number} is on Turn ${activeSession.current_turn}. Click any building on the 3D campus to jump directly into its workspace.`
                : 'Start your first QuickBite session to unlock live Socratic mentoring grounded in real financial data.'
            }
          />

          <GlassPanel className="space-y-3 p-5">
            <h2 className="text-sm font-bold text-[#172C2B]">Three Learning Dimensions</h2>
            {(['concept_connections', 'decision_reasoning', 'practical_application'] as const).map(
              (dim, idx) => {
                const raw = progress.dimension_averages[dim];
                return (
                  <AnimatedProgressBar
                    key={dim}
                    label={formatLabel(dim)}
                    value={raw !== null && raw !== undefined ? toNumber(raw) : 0}
                    tone={idx === 0 ? 'primary' : idx === 1 ? 'teal' : 'positive'}
                  />
                );
              },
            )}
          </GlassPanel>
        </div>
      </div>

      {/* Trends & Recent Sessions */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7">
          {trendData.length > 0 ? (
            <ChartPanel
              title="Learning Evaluation Trajectory"
              subtitle="Persisted rubric evaluation scores over time"
              badge={<Badge variant="teal">Real PostgreSQL Data</Badge>}
            >
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trendData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                    <XAxis dataKey="label" stroke="#6F8582" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} stroke="#6F8582" tick={{ fontSize: 11 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#FFFFFF',
                        borderColor: 'rgba(139,124,255,0.4)',
                        borderRadius: 12,
                      }}
                    />
                    <Line
                      type="monotone"
                      dataKey="score"
                      stroke="#12B8AE"
                      strokeWidth={2.5}
                      dot={{ fill: '#087F80', r: 4 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </ChartPanel>
          ) : (
            <EmptyState
              title="No rubric evaluations recorded yet"
              description="Submit a reflection or framework analysis to the Learning Evaluator AI to see your performance trend."
            />
          )}
        </div>

        <GlassPanel className="p-5 lg:col-span-5">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-[#172C2B]">Recent Startup Sessions</h2>
            <Link to="/compare" className="text-xs font-semibold text-[#087F80] hover:underline">
              Compare →
            </Link>
          </div>
          <div className="mt-3 space-y-2.5">
            {sessions.length === 0 ? (
              <p className="text-xs text-[#6F8582]">No sessions yet.</p>
            ) : (
              sessions.slice(0, 4).map((s) => (
                <Link
                  key={s.id}
                  to={s.status === 'completed' ? `/sessions/${s.id}/results` : `/sessions/${s.id}/hub`}
                  className="flex items-center justify-between rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-3 transition-colors hover:border-[#12B8AE]/45"
                >
                  <div>
                    <p className="text-sm font-semibold text-[#172C2B]">
                      QuickBite Session #{s.session_number}
                    </p>
                    <p className="text-[11px] text-[#6F8582]">
                      Turn {s.current_turn} · {formatDateTime(s.started_at)}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant={s.status === 'completed' ? 'emerald' : 'indigo'}>
                      {formatLabel(s.status)}
                    </Badge>
                    <ArrowRight className="h-3.5 w-3.5 text-[#6F8582]" />
                  </div>
                </Link>
              ))
            )}
          </div>
        </GlassPanel>
      </div>
    </div>
  );
}
