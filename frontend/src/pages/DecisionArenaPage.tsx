import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Play, Sliders } from 'lucide-react';
import { sessionApi } from '../api/services';
import {
  Badge,
  Card,
  ErrorBanner,
  LoadingBlock,
  MetricTile,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatDateTime, formatINR, formatLabel, formatPercent, makeIdempotencyKey, toNumber } from '../lib/format';
import type { DecisionExecutionResponse, DecisionType } from '../types/api';

export function DecisionArenaPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();

  const [decisionType, setDecisionType] = useState<DecisionType>('strategy');
  const [summary, setSummary] = useState('');
  const [rationale, setRationale] = useState('');
  const [marketingSpend, setMarketingSpend] = useState(25000);
  const [deliveryInvestment, setDeliveryInvestment] = useState(20000);
  const [teamInvestment, setTeamInvestment] = useState(15000);
  const [techInvestment, setTechInvestment] = useState(10000);
  const [pricePerOrder, setPricePerOrder] = useState(320);
  const [discountPercent, setDiscountPercent] = useState(5);
  const [lastOutcome, setLastOutcome] = useState<DecisionExecutionResponse | null>(null);

  const stateQuery = useQuery({
    queryKey: ['state', sessionId],
    queryFn: () => sessionApi.getState(sessionId!),
    enabled: Boolean(sessionId),
  });

  const snapshotsQuery = useQuery({
    queryKey: ['snapshots', sessionId],
    queryFn: () => sessionApi.listSnapshots(sessionId!),
    enabled: Boolean(sessionId),
  });

  const decisionsQuery = useQuery({
    queryKey: ['decisions', sessionId],
    queryFn: () => sessionApi.listDecisions(sessionId!),
    enabled: Boolean(sessionId),
  });

  const submitMutation = useMutation({
    mutationFn: () =>
      sessionApi.submitDecision(sessionId!, {
        idempotency_key: makeIdempotencyKey('decision'),
        decision_type: decisionType,
        summary: summary.trim(),
        rationale: rationale.trim() || undefined,
        marketing_spend: marketingSpend,
        delivery_capacity_investment: deliveryInvestment,
        team_investment: teamInvestment,
        tech_investment: techInvestment,
        price_per_order: pricePerOrder,
        discount_percent: discountPercent,
      }),
    onSuccess: async (res) => {
      setLastOutcome(res);
      setSummary('');
      setRationale('');
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['state', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['session', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['snapshots', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['decisions', sessionId] }),
      ]);
    },
  });

  if (stateQuery.isLoading || snapshotsQuery.isLoading) {
    return <LoadingBlock label="Loading Decision Arena simulation state..." />;
  }

  if (stateQuery.error) {
    return <ErrorBanner error={stateQuery.error} onRetry={() => void stateQuery.refetch()} />;
  }

  const state = stateQuery.data!;
  const snapshots = snapshotsQuery.data ?? [];
  const decisions = decisionsQuery.data ?? [];
  const totalOutlay = marketingSpend + deliveryInvestment + teamInvestment + techInvestment;
  const availableCash = toNumber(state.cash_balance);
  const satisfaction = toNumber((state.extra_metrics?.customer_satisfaction as string | number | undefined) ?? state.brand_reputation);

  const chartData = snapshots.map((snap) => ({
    turn: `T${snap.turn_number}`,
    cash: toNumber(snap.cash_balance),
    revenue: toNumber(snap.period_revenue),
    expenses: toNumber(snap.period_expenses),
    orders: snap.orders_fulfilled,
  }));

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="border-b border-slate-200 pb-5">
        <Badge variant="indigo">
          <Sliders className="h-3.5 w-3.5" />
          <span>Decision Arena · Deterministic Simulation</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-slate-900">Turn {state.turn_number} Business Decisions</h1>
        <p className="mt-1 text-sm text-slate-600">
          Allocate QuickBite&apos;s capital across marketing, delivery fleet, team, and tech. Every financial and operational outcome is computed deterministically by the backend.
        </p>
      </div>

      {/* Persisted Metrics Grid */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <MetricTile
          label="Cash Balance"
          value={formatINR(state.cash_balance)}
          subtext={`Monthly burn: ${formatINR(state.monthly_burn_rate)}`}
          tone={availableCash < 100000 ? 'danger' : 'positive'}
        />
        <MetricTile
          label="Revenue & Expenses"
          value={formatINR(state.cumulative_revenue)}
          subtext={`Cumulative expenses: ${formatINR(state.cumulative_expenses)}`}
        />
        <MetricTile
          label="Customers & CAC"
          value={`${state.active_customers} active`}
          subtext={`CAC: ${formatINR(state.customer_acquisition_cost)} · Retention: ${formatPercent(state.customer_retention_rate)}`}
        />
        <MetricTile
          label="Operations & Reputation"
          value={`${state.operational_capacity} cap`}
          subtext={`Orders: ${state.total_orders} · Sat: ${satisfaction.toFixed(1)} · Morale: ${formatPercent(state.team_morale, '')} · Share: ${formatPercent(state.market_share)}`}
        />
      </div>

      {/* Recharts Snapshot Visualization */}
      {chartData.length > 0 ? (
        <Card className="p-5">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-900">Persisted Financial Trajectory</h2>
              <p className="text-xs text-slate-500">Actual turn-by-turn snapshots from PostgreSQL</p>
            </div>
            <Badge variant="emerald">Authoritative Snapshots</Badge>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="turn" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip formatter={(val: number) => formatINR(val)} />
                <Legend />
                <Line type="monotone" dataKey="cash" name="Cash Balance (INR)" stroke="#4f46e5" strokeWidth={2.5} />
                <Line type="monotone" dataKey="revenue" name="Period Revenue (INR)" stroke="#059669" strokeWidth={2} />
                <Line type="monotone" dataKey="expenses" name="Period Expenses (INR)" stroke="#e11d48" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-5">
        {/* Decision Form */}
        <Card className="p-6 lg:col-span-3">
          <h2 className="text-lg font-semibold text-slate-900">Execute Next Business Decision</h2>
          <p className="mt-1 text-xs text-slate-600">
            Planned discretionary spend: <strong className="text-slate-900">{formatINR(totalOutlay)}</strong> of{' '}
            <strong className="text-slate-900">{formatINR(availableCash)}</strong> available cash.
          </p>

          {lastOutcome ? (
            <div className="mt-4">
              <SuccessBanner
                message={`Turn ${lastOutcome.executed_turn} executed! Net cash balance is now ${formatINR(
                  lastOutcome.business_state.cash_balance,
                )} with ${lastOutcome.snapshot.orders_fulfilled} orders fulfilled.`}
              />
            </div>
          ) : null}

          {submitMutation.error ? (
            <div className="mt-4">
              <ErrorBanner error={submitMutation.error} title="Decision validation or execution failed" />
            </div>
          ) : null}

          <form
            onSubmit={(e) => {
              e.preventDefault();
              submitMutation.mutate();
            }}
            className="mt-4 space-y-4"
          >
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="dec-type" className="block text-xs font-semibold uppercase text-slate-600">
                  Decision Category
                </label>
                <select
                  id="dec-type"
                  value={decisionType}
                  onChange={(e) => setDecisionType(e.target.value as DecisionType)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="strategy">Strategy</option>
                  <option value="operations">Operations</option>
                  <option value="marketing">Marketing</option>
                  <option value="pricing">Pricing</option>
                  <option value="hiring">Hiring / HR</option>
                  <option value="product">Product / Tech</option>
                </select>
              </div>
              <div>
                <label htmlFor="dec-summary" className="block text-xs font-semibold uppercase text-slate-600">
                  Decision Summary
                </label>
                <input
                  id="dec-summary"
                  type="text"
                  required
                  minLength={3}
                  value={summary}
                  onChange={(e) => setSummary(e.target.value)}
                  placeholder="e.g., Expand delivery fleet before scaling marketing"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="dec-mkt" className="block text-xs font-semibold text-slate-700">
                  Marketing Spend (INR)
                </label>
                <input
                  id="dec-mkt"
                  type="number"
                  min={0}
                  step={1000}
                  value={marketingSpend}
                  onChange={(e) => setMarketingSpend(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums"
                />
              </div>
              <div>
                <label htmlFor="dec-del" className="block text-xs font-semibold text-slate-700">
                  Delivery Capacity Investment (INR)
                </label>
                <input
                  id="dec-del"
                  type="number"
                  min={0}
                  step={1000}
                  value={deliveryInvestment}
                  onChange={(e) => setDeliveryInvestment(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums"
                />
              </div>
              <div>
                <label htmlFor="dec-team" className="block text-xs font-semibold text-slate-700">
                  Team & HR Investment (INR)
                </label>
                <input
                  id="dec-team"
                  type="number"
                  min={0}
                  step={1000}
                  value={teamInvestment}
                  onChange={(e) => setTeamInvestment(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums"
                />
              </div>
              <div>
                <label htmlFor="dec-tech" className="block text-xs font-semibold text-slate-700">
                  Technology Investment (INR)
                </label>
                <input
                  id="dec-tech"
                  type="number"
                  min={0}
                  step={1000}
                  value={techInvestment}
                  onChange={(e) => setTechInvestment(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums"
                />
              </div>
              <div>
                <label htmlFor="dec-price" className="block text-xs font-semibold text-slate-700">
                  Price per Order (₹150 – ₹800)
                </label>
                <input
                  id="dec-price"
                  type="number"
                  min={150}
                  max={800}
                  step={10}
                  value={pricePerOrder}
                  onChange={(e) => setPricePerOrder(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums"
                />
              </div>
              <div>
                <label htmlFor="dec-disc" className="block text-xs font-semibold text-slate-700">
                  Discount % (0% – 40%)
                </label>
                <input
                  id="dec-disc"
                  type="number"
                  min={0}
                  max={40}
                  step={1}
                  value={discountPercent}
                  onChange={(e) => setDiscountPercent(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums"
                />
              </div>
            </div>

            <div>
              <label htmlFor="dec-rat" className="block text-xs font-semibold uppercase text-slate-600">
                Strategic Rationale & Expected Trade-offs
              </label>
              <textarea
                id="dec-rat"
                rows={3}
                value={rationale}
                onChange={(e) => setRationale(e.target.value)}
                placeholder="Explain why you chose this allocation and what risks you anticipate..."
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <button
              type="submit"
              disabled={submitMutation.isPending}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <Play className="h-4 w-4" />
              <span>{submitMutation.isPending ? 'Running Simulation...' : 'Submit Decision & Run Turn'}</span>
            </button>
          </form>
        </Card>

        {/* Decision History */}
        <Card className="p-6 lg:col-span-2">
          <h2 className="text-lg font-semibold text-slate-900">Decision History ({decisions.length})</h2>
          <div className="mt-4 space-y-3 max-h-[540px] overflow-y-auto">
            {decisions.length === 0 ? (
              <p className="text-sm text-slate-500">
                No decisions submitted yet. Your executed decisions and calculated impacts will appear here.
              </p>
            ) : (
              [...decisions].reverse().map((d) => (
                <div key={d.id} className="rounded-xl border border-slate-200 p-3.5 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-slate-900">Turn {d.turn_number}</span>
                    <Badge variant="slate">{formatLabel(d.decision_type)}</Badge>
                  </div>
                  <p className="mt-1.5 font-medium text-slate-800">{d.summary}</p>
                  {d.rationale ? <p className="mt-1 text-slate-600">{d.rationale}</p> : null}
                  <div className="mt-2 flex items-center justify-between border-t border-slate-100 pt-2 text-[11px] text-slate-500">
                    <span>Financial impact: {formatINR(d.financial_impact)}</span>
                    <span>{formatDateTime(d.created_at)}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
