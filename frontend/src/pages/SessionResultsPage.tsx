import { useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { CheckCircle2, RotateCcw, Trophy } from 'lucide-react';
import { sessionApi } from '../api/services';
import {
  Badge,
  Card,
  ErrorBanner,
  InfoCallout,
  LoadingBlock,
  MetricTile,
} from '../components/ui/Primitives';
import { formatINR, formatLabel, toNumber } from '../lib/format';

export function SessionResultsPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const resultQuery = useQuery({
    queryKey: ['session-result', sessionId],
    queryFn: () => sessionApi.getResult(sessionId!),
    enabled: Boolean(sessionId),
  });

  const completeMutation = useMutation({
    mutationFn: () => sessionApi.complete(sessionId!),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['session-result', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['session', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['sessions'] }),
      ]);
    },
  });

  const replayMutation = useMutation({
    mutationFn: () => sessionApi.replay(sessionId!),
    onSuccess: async (newSession) => {
      await queryClient.invalidateQueries({ queryKey: ['sessions'] });
      navigate(`/sessions/${newSession.id}/hub`);
    },
  });

  if (resultQuery.isLoading) {
    return <LoadingBlock label="Compiling complete session results and historical snapshots..." />;
  }

  if (resultQuery.error || !resultQuery.data) {
    return <ErrorBanner error={resultQuery.error} onRetry={() => void resultQuery.refetch()} />;
  }

  const data = resultQuery.data;
  const chartData = data.snapshots.map((s) => ({
    turn: `T${s.turn_number}`,
    cash: toNumber(s.cash_balance),
    revenue: toNumber(s.period_revenue),
    netProfit: toNumber(s.net_profit),
  }));

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 border-b border-slate-200 pb-5 sm:flex-row sm:items-end">
        <div>
          <div className="flex items-center gap-2">
            <Badge variant={data.is_completed ? 'emerald' : 'indigo'}>
              <Trophy className="h-3.5 w-3.5" />
              <span>{data.is_completed ? 'Completed Session Result' : 'In-Progress Session Snapshot'}</span>
            </Badge>
            <Badge variant="slate">Session #{data.session.session_number}</Badge>
          </div>
          <h1 className="mt-2 text-2xl font-bold text-slate-900">Session Results & Performance Breakdown</h1>
        </div>

        <div className="flex flex-wrap gap-2">
          {!data.is_completed ? (
            <button
              type="button"
              disabled={completeMutation.isPending}
              onClick={() => completeMutation.mutate()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
            >
              <CheckCircle2 className="h-4 w-4" />
              <span>{completeMutation.isPending ? 'Completing...' : 'Complete & Lock Session Result'}</span>
            </button>
          ) : null}
          <button
            type="button"
            disabled={replayMutation.isPending}
            onClick={() => replayMutation.mutate()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <RotateCcw className="h-4 w-4" />
            <span>{replayMutation.isPending ? 'Starting Replay...' : 'Replay QuickBite (New Session)'}</span>
          </button>
        </div>
      </div>

      {completeMutation.error ? <ErrorBanner error={completeMutation.error} /> : null}
      {replayMutation.error ? <ErrorBanner error={replayMutation.error} /> : null}

      {/* Deterministic Financial Summary */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricTile
          label="Final Cash Balance"
          value={formatINR(data.business_state.cash_balance)}
          tone={toNumber(data.business_state.cash_balance) >= 300000 ? 'positive' : 'warning'}
        />
        <MetricTile label="Cumulative Revenue" value={formatINR(data.business_state.cumulative_revenue)} />
        <MetricTile
          label="Cumulative Expenses"
          value={formatINR(data.business_state.cumulative_expenses)}
        />
        <MetricTile
          label="Overall Outcome"
          value={
            data.persisted_result
              ? `${data.persisted_result.overall_score}/100`
              : formatLabel(data.session.status)
          }
          subtext={data.persisted_result ? formatLabel(data.persisted_result.outcome_status) : 'Complete session to lock score'}
        />
      </div>

      {chartData.length > 0 ? (
        <Card className="p-6">
          <h2 className="text-base font-semibold text-slate-900">Turn-by-Turn Cash & Revenue History</h2>
          <div className="mt-4 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="turn" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip formatter={(v: number) => formatINR(v)} />
                <Legend />
                <Area type="monotone" dataKey="cash" name="Cash Balance" stroke="#4f46e5" fill="#e0e7ff" />
                <Area type="monotone" dataKey="revenue" name="Period Revenue" stroke="#059669" fill="#d1fae5" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>
      ) : null}

      <div className="grid gap-6 md:grid-cols-3">
        <Card className="p-5">
          <h3 className="text-sm font-bold uppercase text-slate-500">Activity Summary</h3>
          <dl className="mt-3 space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-slate-600">Decisions Executed</dt>
              <dd className="font-bold text-slate-900">{data.decisions.length}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-600">Campaigns Launched</dt>
              <dd className="font-bold text-slate-900">{data.campaigns.length}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-600">Crises Encountered</dt>
              <dd className="font-bold text-slate-900">{data.crises.length}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-600">Reflections Submitted</dt>
              <dd className="font-bold text-slate-900">{data.reflections.length}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-600">Rubric Evaluations</dt>
              <dd className="font-bold text-slate-900">{data.evaluations.length}</dd>
            </div>
          </dl>
        </Card>

        <Card className="p-5 md:col-span-2">
          <h3 className="text-sm font-bold uppercase text-slate-500">AI Observations & Improvement Areas</h3>
          <div className="mt-3">
            <InfoCallout title="Clear Separation">
              {String(
                data.ai_observations.disclaimer ||
                  'AI evaluation observations are derived strictly from submitted learner evidence and kept separate from deterministic financial metrics.',
              )}
            </InfoCallout>
          </div>
          {data.evaluations.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">
              No rubric evaluations recorded for this session yet.
            </p>
          ) : (
            <div className="mt-3 space-y-2 text-xs text-slate-700">
              {data.evaluations.slice(0, 3).map((ev) => (
                <div key={ev.id} className="rounded-lg bg-slate-50 p-3 ring-1 ring-slate-200">
                  <div className="flex items-center justify-between">
                    <strong>Score: {ev.score}/100 ({formatLabel(ev.mastery_level)})</strong>
                    <span className="text-slate-500">v{ev.evaluation_version}</span>
                  </div>
                  {ev.improvements ? <p className="mt-1">Improvements: {ev.improvements}</p> : null}
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
