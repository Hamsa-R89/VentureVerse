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
import { BarChart3 } from 'lucide-react';
import { learnerApi } from '../api/services';
import {
  Badge,
  Card,
  EmptyState,
  ErrorBanner,
  LoadingBlock,
  MetricTile,
} from '../components/ui/Primitives';
import { formatDateTime, formatLabel, formatPercent, toNumber } from '../lib/format';

export function ProgressDashboardPage() {
  const progressQuery = useQuery({
    queryKey: ['learner-progress'],
    queryFn: () => learnerApi.getProgress(),
  });

  if (progressQuery.isLoading) {
    return <LoadingBlock label="Aggregating your persisted learning analytics..." />;
  }

  if (progressQuery.error || !progressQuery.data) {
    return <ErrorBanner error={progressQuery.error} onRetry={() => void progressQuery.refetch()} />;
  }

  const p = progressQuery.data;
  const trendData = p.learning_trends.map((pt, idx) => ({
    label: `Eval ${idx + 1}`,
    score: toNumber(pt.score),
    scope: formatLabel(pt.evaluation_scope),
  }));

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="border-b border-slate-200 pb-5">
        <Badge variant="indigo">
          <BarChart3 className="h-3.5 w-3.5" />
          <span>Learner Progress Dashboard</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-slate-900">Your Learning Analytics & Mastery</h1>
        <p className="mt-1 text-sm text-slate-600">
          Computed strictly from your persisted PostgreSQL sessions, missions, and latest rubric evaluations. Unassessed work is never counted as zero.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricTile
          label="Sessions"
          value={`${p.sessions_completed} / ${p.total_sessions_started}`}
          subtext="Completed / started"
        />
        <MetricTile
          label="Missions Completed"
          value={`${p.missions_completed} / ${p.total_missions_tracked}`}
          subtext={`Completion rate: ${formatPercent(p.mission_completion_rate)}`}
        />
        <MetricTile
          label="Average Evaluation Score"
          value={p.average_evaluation_score !== null ? `${p.average_evaluation_score}/100` : 'Unassessed'}
          subtext={`${p.total_evaluations} total evaluation(s)`}
        />
        <MetricTile
          label="Concepts Evaluated"
          value={`${p.concept_mastery.length}`}
          subtext="Tracked across latest evaluations"
        />
      </div>

      {/* 3 Learning Progress Dimensions */}
      <Card className="p-6">
        <h2 className="text-base font-semibold text-slate-900">Three Core Learning Dimensions</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          {(['concept_connections', 'decision_reasoning', 'practical_application'] as const).map((dim) => {
            const val = p.dimension_averages[dim];
            const pct = val !== null && val !== undefined ? toNumber(val) : null;
            return (
              <div key={dim} className="rounded-xl border border-slate-200 p-4">
                <div className="flex items-center justify-between text-xs font-semibold">
                  <span className="text-slate-700">{formatLabel(dim)}</span>
                  <span className="text-indigo-700 tabular-nums">{pct !== null ? `${pct.toFixed(1)}%` : 'Unassessed'}</span>
                </div>
                <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-indigo-600 transition-all"
                    style={{ width: `${pct !== null ? Math.min(100, Math.max(0, pct)) : 0}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </Card>

      {/* Learning Trends Chart */}
      {trendData.length > 0 ? (
        <Card className="p-6">
          <h2 className="text-base font-semibold text-slate-900">Evaluation Score Trend Over Time</h2>
          <div className="mt-4 h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Line type="monotone" dataKey="score" name="Evaluation Score" stroke="#4f46e5" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      ) : (
        <EmptyState
          title="No rubric evaluations yet"
          description="Submit a reflection or framework analysis to the Gemini Learning Evaluator to see your learning trend chart."
        />
      )}

      {/* Concept Mastery */}
      {p.concept_mastery.length > 0 ? (
        <Card className="p-6">
          <h2 className="text-base font-semibold text-slate-900">Concept-Level Mastery</h2>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-4">Concept</th>
                  <th className="py-2 pr-4">Latest Score</th>
                  <th className="py-2 pr-4">Mastery Band</th>
                  <th className="py-2">Last Evaluated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {p.concept_mastery.map((cm) => (
                  <tr key={cm.concept_id}>
                    <td className="py-2.5 pr-4 font-semibold text-slate-900">{cm.concept_name}</td>
                    <td className="py-2.5 pr-4 tabular-nums">{cm.latest_score}/100</td>
                    <td className="py-2.5 pr-4">
                      <Badge variant={cm.mastery_level === 'mastery' ? 'emerald' : 'indigo'}>
                        {formatLabel(cm.mastery_level)}
                      </Badge>
                    </td>
                    <td className="py-2.5 text-xs text-slate-500">{formatDateTime(cm.last_evaluated_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      ) : null}
    </div>
  );
}
