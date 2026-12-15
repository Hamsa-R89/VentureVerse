import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Calculator, Save, Wallet } from 'lucide-react';
import { frameworkApi, sessionApi } from '../api/services';
import { MiniatureDepartmentScene } from '../components/three/environments/MiniatureDepartmentScene';
import {
  Badge,
  ChartPanel,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  InfoCallout,
  LoadingBlock,
  MetricTile,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatINR, toNumber } from '../lib/format';

export function FinanceManagementPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();

  const [fixedCosts, setFixedCosts] = useState('120000');
  const [variableCost, setVariableCost] = useState('195');
  const [pricePerOrder, setPricePerOrder] = useState('320');
  const [summaryNotes, setSummaryNotes] = useState(
    'QuickBite unit economics break-even analysis based on current pricing and delivery costs.',
  );
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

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

  const breakEvenQuery = useQuery({
    queryKey: ['frameworks', sessionId, 'break_even'],
    queryFn: () => frameworkApi.list(sessionId!, 'break_even'),
    enabled: Boolean(sessionId),
  });

  const saveBreakEvenMutation = useMutation({
    mutationFn: () =>
      frameworkApi.create(sessionId!, {
        framework_type: 'break_even',
        title: `Turn ${stateQuery.data?.turn_number ?? 0} Break-Even Check`,
        content_json: {
          fixed_costs_inr: fixedCosts,
          variable_cost_per_order_inr: variableCost,
          price_per_order_inr: pricePerOrder,
          assumptions: 'Calculated via Finance Control Room',
        },
        summary_notes: summaryNotes.trim(),
      }),
    onSuccess: async (saved) => {
      setSavedMsg(
        `Persisted Decimal break-even calculation: ${String(
          saved.calculated_metrics_json.break_even_orders,
        )} orders (${formatINR(String(saved.calculated_metrics_json.break_even_revenue_inr))}).`,
      );
      await queryClient.invalidateQueries({ queryKey: ['frameworks', sessionId, 'break_even'] });
    },
  });

  if (stateQuery.isLoading || snapshotsQuery.isLoading) {
    return <LoadingBlock label="Loading Finance Control Room metrics..." />;
  }

  if (stateQuery.error || !stateQuery.data) {
    return <ErrorBanner error={stateQuery.error} onRetry={() => void stateQuery.refetch()} />;
  }

  const state = stateQuery.data;
  const snapshots = snapshotsQuery.data ?? [];
  const breakEvens = breakEvenQuery.data ?? [];
  const latestBe = breakEvens[0] ?? null;

  const netProfit = toNumber(state.cumulative_revenue) - toNumber(state.cumulative_expenses);
  const runwayMonths =
    toNumber(state.monthly_burn_rate) > 0
      ? (toNumber(state.cash_balance) / toNumber(state.monthly_burn_rate)).toFixed(1)
      : 'Cash-flow positive';

  const chartData = snapshots.map((s) => ({
    turn: `T${s.turn_number}`,
    cash: toNumber(s.cash_balance),
    revenue: toNumber(s.period_revenue),
    expenses: toNumber(s.period_expenses),
    netProfit: toNumber(s.net_profit),
  }));

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="border-b border-[#C9E4DE] pb-5">
        <Badge variant="emerald">
          <Wallet className="h-3.5 w-3.5" />
          <span>Finance Control Room · Deterministic Decimal Ledger</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">Financial Management &amp; Control Room</h1>
        <p className="mt-1 text-sm text-[#6F8582]">
          Real-time cash position, cumulative revenue/expenses, monthly burn, and backend-computed Decimal break-even modeling.
        </p>
      </div>

      <MiniatureDepartmentScene
        department="finance"
        title="Finance Control Room · Live Miniature Desk"
        metrics={[
          `Cash: ${formatINR(state.cash_balance)}`,
          `Revenue: ${formatINR(state.cumulative_revenue)}`,
          `Net Profit: ${formatINR(netProfit)}`,
          `Runway: ${runwayMonths}`,
        ]}
        accentColor="#087F80"
        height={220}
      />

      {/* Authoritative KPI Tiles */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricTile
          label="Cash Position"
          value={formatINR(state.cash_balance)}
          subtext={`Est. runway: ${runwayMonths}${runwayMonths === 'Cash-flow positive' ? '' : ' periods'}`}
          tone={toNumber(state.cash_balance) < 100000 ? 'danger' : 'positive'}
        />
        <MetricTile
          label="Cumulative Revenue"
          value={formatINR(state.cumulative_revenue)}
          subtext={`Avg Order Value: ${formatINR(state.average_order_value)}`}
        />
        <MetricTile
          label="Cumulative Expenses"
          value={formatINR(state.cumulative_expenses)}
          subtext={`Monthly Burn: ${formatINR(state.monthly_burn_rate)}`}
        />
        <MetricTile
          label="Cumulative Net Profit"
          value={formatINR(netProfit)}
          subtext={`CAC: ${formatINR(state.customer_acquisition_cost)}`}
          tone={netProfit >= 0 ? 'positive' : 'danger'}
        />
      </div>

      <InfoCallout title="Scope Transparency (No Fabricated Forecasts)">
        All financial charts below display actual persisted PostgreSQL snapshots and Decimal break-even calculations. Multi-quarter balance-sheet statements, debt/equity fundraising rounds, and tax schedules are planned backend modules and are intentionally not simulated with fake numbers.
      </InfoCallout>

      {/* Financial Charts */}
      <div className="grid gap-6 lg:grid-cols-2">
        <ChartPanel title="Cash Balance Trajectory" subtitle="Persisted period-end cash reserves">
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                <XAxis dataKey="turn" stroke="#6F8582" tick={{ fontSize: 11 }} />
                <YAxis stroke="#6F8582" tick={{ fontSize: 11 }} />
                <Tooltip
                  formatter={(v: number) => formatINR(v)}
                  contentStyle={{ backgroundColor: '#FFFFFF', borderColor: 'rgba(139,124,255,0.4)', borderRadius: 12 }}
                />
                <Area type="monotone" dataKey="cash" name="Cash Balance" stroke="#087F80" fill="rgba(139,124,255,0.22)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartPanel>

        <ChartPanel title="Period Revenue vs. Expenses" subtitle="Deterministic P&L per turn">
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                <XAxis dataKey="turn" stroke="#6F8582" tick={{ fontSize: 11 }} />
                <YAxis stroke="#6F8582" tick={{ fontSize: 11 }} />
                <Tooltip
                  formatter={(v: number) => formatINR(v)}
                  contentStyle={{ backgroundColor: '#FFFFFF', borderColor: 'rgba(55,214,192,0.4)', borderRadius: 12 }}
                />
                <Legend />
                <Bar dataKey="revenue" name="Revenue" fill="#087F80" radius={[4, 4, 0, 0]} />
                <Bar dataKey="expenses" name="Expenses" fill="#F43F5E" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartPanel>
      </div>

      {/* Live Backend Decimal Break-Even Modeling */}
      <GlassPanel elevated className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Calculator className="h-5 w-5 text-[#087F80]" />
            <h2 className="text-lg font-semibold text-[#172C2B]">Decimal Break-Even Analyzer (Persisted)</h2>
          </div>
          {latestBe ? (
            <Badge variant="emerald">
              Latest: {String(latestBe.calculated_metrics_json.break_even_orders)} orders to break even
            </Badge>
          ) : null}
        </div>

        {savedMsg ? (
          <div className="mt-4">
            <SuccessBanner message={savedMsg} />
          </div>
        ) : null}
        {saveBreakEvenMutation.error ? (
          <div className="mt-4">
            <ErrorBanner error={saveBreakEvenMutation.error} />
          </div>
        ) : null}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            setSavedMsg(null);
            saveBreakEvenMutation.mutate();
          }}
          className="mt-4 grid gap-4 sm:grid-cols-3"
        >
          <div>
            <label htmlFor="fin-fixed" className="block text-xs font-semibold text-[#6F8582]">
              Fixed Costs (INR)
            </label>
            <input
              id="fin-fixed"
              type="number"
              min={0}
              required
              value={fixedCosts}
              onChange={(e) => setFixedCosts(e.target.value)}
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm tabular-nums"
            />
          </div>
          <div>
            <label htmlFor="fin-var" className="block text-xs font-semibold text-[#6F8582]">
              Variable Cost / Order (INR)
            </label>
            <input
              id="fin-var"
              type="number"
              min={0}
              required
              value={variableCost}
              onChange={(e) => setVariableCost(e.target.value)}
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm tabular-nums"
            />
          </div>
          <div>
            <label htmlFor="fin-price" className="block text-xs font-semibold text-[#6F8582]">
              Price / Order (INR)
            </label>
            <input
              id="fin-price"
              type="number"
              min={1}
              required
              value={pricePerOrder}
              onChange={(e) => setPricePerOrder(e.target.value)}
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm tabular-nums"
            />
          </div>
          <div className="sm:col-span-3">
            <label htmlFor="fin-notes" className="block text-xs font-semibold text-[#6F8582]">
              Financial Notes
            </label>
            <input
              id="fin-notes"
              type="text"
              required
              minLength={10}
              value={summaryNotes}
              onChange={(e) => setSummaryNotes(e.target.value)}
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
            />
          </div>
          <div className="sm:col-span-3">
            <GlowButton type="submit" disabled={saveBreakEvenMutation.isPending}>
              <Save className="h-4 w-4" />
              <span>{saveBreakEvenMutation.isPending ? 'Calculating...' : 'Calculate & Persist Break-Even'}</span>
            </GlowButton>
          </div>
        </form>
      </GlassPanel>
    </div>
  );
}
