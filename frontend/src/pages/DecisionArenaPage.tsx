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
import { Play, Send, Sliders } from 'lucide-react';
import { aiApi, sessionApi } from '../api/services';
import { AICharacterCard } from '../components/ai/AICharacterCard';
import {
  Badge,
  ChartPanel,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  LoadingBlock,
  MetricTile,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatDateTime, formatINR, formatLabel, formatPercent, makeIdempotencyKey, toNumber } from '../lib/format';
import type { BusinessMentorResponse, DecisionExecutionResponse, DecisionType } from '../types/api';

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

  // Embedded live Gemini Socratic Business Mentor state
  const [mentorQuestion, setMentorQuestion] = useState('');
  const [mentorReply, setMentorReply] = useState<BusinessMentorResponse | null>(null);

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

  const mentorMutation = useMutation({
    mutationFn: () =>
      aiApi.askMentor(sessionId!, {
        question: mentorQuestion.trim(),
        focus_area: 'general',
      }),
    onSuccess: (res) => {
      setMentorReply(res);
      setMentorQuestion('');
    },
  });

  if (stateQuery.isLoading || snapshotsQuery.isLoading) {
    return <LoadingBlock label="Loading Decision Arena & Business Mentor..." />;
  }

  if (stateQuery.error || !stateQuery.data) {
    return <ErrorBanner error={stateQuery.error} onRetry={() => void stateQuery.refetch()} />;
  }

  const state = stateQuery.data;
  const snapshots = snapshotsQuery.data ?? [];
  const decisions = decisionsQuery.data ?? [];
  const totalOutlay = marketingSpend + deliveryInvestment + teamInvestment + techInvestment;
  const availableCash = toNumber(state.cash_balance);
  const satisfaction = toNumber(
    (state.extra_metrics?.customer_satisfaction as string | number | undefined) ?? state.brand_reputation,
  );

  const chartData = snapshots.map((snap) => ({
    turn: `T${snap.turn_number}`,
    cash: toNumber(snap.cash_balance),
    revenue: toNumber(snap.period_revenue),
    expenses: toNumber(snap.period_expenses),
  }));

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="border-b border-white/10 pb-5">
        <Badge variant="indigo">
          <Sliders className="h-3.5 w-3.5" />
          <span>Decision Arena &amp; Live AI Mentor · Turn {state.turn_number}</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#F5F7FF]">
          Strategic Decision Workspace
        </h1>
        <p className="mt-1 text-sm text-[#9BA9C2]">
          Configure capital allocation and pricing on the left, or consult your Socratic Gemini Business Mentor on the right before executing.
        </p>
      </div>

      {/* Persisted Metrics Row */}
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
          subtext={`Expenses: ${formatINR(state.cumulative_expenses)}`}
        />
        <MetricTile
          label="Customers & CAC"
          value={`${state.active_customers} active`}
          subtext={`CAC: ${formatINR(state.customer_acquisition_cost)} · Retention: ${formatPercent(state.customer_retention_rate)}`}
        />
        <MetricTile
          label="Operations & Reputation"
          value={`${state.operational_capacity} cap`}
          subtext={`Orders: ${state.total_orders} · Sat: ${satisfaction.toFixed(1)} · Morale: ${formatPercent(state.team_morale, '')}`}
        />
      </div>

      {/* Split Workspace: Left Decision Form | Right Live Gemini Business Mentor */}
      <div className="grid gap-6 lg:grid-cols-12">
        <GlassPanel elevated className="p-6 lg:col-span-7">
          <h2 className="text-lg font-semibold text-[#F5F7FF]">Execute Turn {state.turn_number + 1} Decision</h2>
          <p className="mt-1 text-xs text-[#9BA9C2]">
            Planned discretionary spend: <strong className="text-[#37D6C0]">{formatINR(totalOutlay)}</strong> of{' '}
            <strong className="text-[#F5F7FF]">{formatINR(availableCash)}</strong> available cash.
          </p>

          {lastOutcome ? (
            <div className="mt-4">
              <SuccessBanner
                message={`Turn ${lastOutcome.executed_turn} executed! Cash balance is now ${formatINR(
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
                <label htmlFor="dec-type" className="block text-xs font-semibold uppercase text-[#9BA9C2]">
                  Decision Category
                </label>
                <select
                  id="dec-type"
                  value={decisionType}
                  onChange={(e) => setDecisionType(e.target.value as DecisionType)}
                  className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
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
                <label htmlFor="dec-summary" className="block text-xs font-semibold uppercase text-[#9BA9C2]">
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
                  className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              {[
                { id: 'dec-mkt', label: 'Marketing Spend (INR)', val: marketingSpend, set: setMarketingSpend, min: 0, max: 500000, step: 1000 },
                { id: 'dec-del', label: 'Delivery Capacity Investment (INR)', val: deliveryInvestment, set: setDeliveryInvestment, min: 0, max: 500000, step: 1000 },
                { id: 'dec-team', label: 'Team & HR Investment (INR)', val: teamInvestment, set: setTeamInvestment, min: 0, max: 500000, step: 1000 },
                { id: 'dec-tech', label: 'Technology Investment (INR)', val: techInvestment, set: setTechInvestment, min: 0, max: 500000, step: 1000 },
                { id: 'dec-price', label: 'Price per Order (₹150 – ₹800)', val: pricePerOrder, set: setPricePerOrder, min: 150, max: 800, step: 10 },
                { id: 'dec-disc', label: 'Discount % (0% – 40%)', val: discountPercent, set: setDiscountPercent, min: 0, max: 40, step: 1 },
              ].map((f) => (
                <div key={f.id}>
                  <label htmlFor={f.id} className="block text-xs font-semibold text-[#9BA9C2]">
                    {f.label}
                  </label>
                  <input
                    id={f.id}
                    type="number"
                    min={f.min}
                    max={f.max}
                    step={f.step}
                    value={f.val}
                    onChange={(e) => f.set(Number(e.target.value))}
                    className="mt-1 w-full rounded-xl border px-3 py-2 text-sm tabular-nums"
                  />
                </div>
              ))}
            </div>

            <div>
              <label htmlFor="dec-rat" className="block text-xs font-semibold uppercase text-[#9BA9C2]">
                Strategic Rationale &amp; Expected Trade-offs
              </label>
              <textarea
                id="dec-rat"
                rows={3}
                value={rationale}
                onChange={(e) => setRationale(e.target.value)}
                placeholder="Explain why you chose this allocation and what risks you anticipate..."
                className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
              />
            </div>

            <GlowButton type="submit" disabled={submitMutation.isPending}>
              <Play className="h-4 w-4" />
              <span>{submitMutation.isPending ? 'Running Simulation...' : 'Submit Decision & Run Turn'}</span>
            </GlowButton>
          </form>
        </GlassPanel>

        {/* Right Split: Live Gemini Business Mentor */}
        <div className="space-y-4 lg:col-span-5">
          <AICharacterCard
            agent="business_mentor"
            status={mentorMutation.isPending ? 'thinking' : mentorMutation.error ? 'error' : 'ready'}
            compact
            message="Ask me about cash runway, pricing elasticity, or delivery capacity bottlenecks before locking in your turn."
          />

          <GlassPanel className="space-y-4 p-5">
            {mentorMutation.error ? (
              <ErrorBanner error={mentorMutation.error} title="Business Mentor unavailable" />
            ) : null}

            <form
              onSubmit={(e) => {
                e.preventDefault();
                mentorMutation.mutate();
              }}
              className="space-y-3"
            >
              <label htmlFor="inline-mentor-q" className="block text-xs font-semibold uppercase text-[#9BA9C2]">
                Ask Socratic Mentor (Live Gemini)
              </label>
              <textarea
                id="inline-mentor-q"
                rows={2}
                required
                minLength={5}
                value={mentorQuestion}
                onChange={(e) => setMentorQuestion(e.target.value)}
                placeholder="e.g., How will increasing marketing spend affect delivery capacity this turn?"
                className="w-full rounded-xl border px-3 py-2 text-sm"
              />
              <GlowButton
                type="submit"
                variant="secondary"
                disabled={mentorMutation.isPending}
                className="w-full text-xs"
              >
                <Send className="h-3.5 w-3.5" />
                <span>{mentorMutation.isPending ? 'Consulting Gemini...' : 'Ask Business Mentor'}</span>
              </GlowButton>
            </form>

            {mentorReply ? (
              <div className="space-y-3 rounded-xl border border-[#8B7CFF]/35 bg-[#0B1020]/70 p-4 text-xs">
                <p className="leading-relaxed text-[#F5F7FF]">{mentorReply.guidance.socratic_guidance}</p>
                {Object.keys(mentorReply.guidance.cited_actual_metrics).length > 0 ? (
                  <div className="rounded-lg bg-[#39D9A5]/10 p-2.5 text-[#A7F3D0]">
                    <p className="font-bold uppercase text-[10px]">Cited Actual Metrics</p>
                    {Object.entries(mentorReply.guidance.cited_actual_metrics).map(([k, v]) => (
                      <p key={k}>
                        {k}: <strong>{v}</strong>
                      </p>
                    ))}
                  </div>
                ) : null}
                {mentorReply.guidance.follow_up_questions.length > 0 ? (
                  <div className="text-[#C4B5FD]">
                    <p className="font-bold uppercase text-[10px]">Socratic Follow-up</p>
                    <p className="mt-0.5">{mentorReply.guidance.follow_up_questions[0]}</p>
                  </div>
                ) : null}
              </div>
            ) : null}
          </GlassPanel>
        </div>
      </div>

      {/* Snapshot Trajectory & Decision History */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7">
          {chartData.length > 0 ? (
            <ChartPanel title="Persisted Financial Trajectory" subtitle="Actual turn snapshots from PostgreSQL">
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                    <XAxis dataKey="turn" stroke="#9BA9C2" tick={{ fontSize: 11 }} />
                    <YAxis stroke="#9BA9C2" tick={{ fontSize: 11 }} />
                    <Tooltip
                      formatter={(val: number) => formatINR(val)}
                      contentStyle={{ backgroundColor: '#111A2E', borderColor: 'rgba(139,124,255,0.4)', borderRadius: 12 }}
                    />
                    <Legend />
                    <Line type="monotone" dataKey="cash" name="Cash Balance" stroke="#8B7CFF" strokeWidth={2.5} />
                    <Line type="monotone" dataKey="revenue" name="Revenue" stroke="#39D9A5" strokeWidth={2} />
                    <Line type="monotone" dataKey="expenses" name="Expenses" stroke="#FF647C" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </ChartPanel>
          ) : null}
        </div>

        <GlassPanel className="p-5 lg:col-span-5">
          <h2 className="text-base font-semibold text-[#F5F7FF]">Decision History ({decisions.length})</h2>
          <div className="mt-3 space-y-2.5 max-h-64 overflow-y-auto">
            {decisions.length === 0 ? (
              <p className="text-xs text-[#9BA9C2]">No decisions submitted yet.</p>
            ) : (
              [...decisions].reverse().map((d) => (
                <div key={d.id} className="rounded-xl border border-white/10 bg-white/5 p-3 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-[#F5F7FF]">Turn {d.turn_number}</span>
                    <Badge variant="slate">{formatLabel(d.decision_type)}</Badge>
                  </div>
                  <p className="mt-1 text-[#F5F7FF]/90">{d.summary}</p>
                  <div className="mt-1.5 flex justify-between text-[11px] text-[#9BA9C2]">
                    <span>Impact: {formatINR(d.financial_impact)}</span>
                    <span>{formatDateTime(d.created_at)}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </GlassPanel>
      </div>
    </div>
  );
}
