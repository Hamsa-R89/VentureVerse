import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { GitCompare } from 'lucide-react';
import { sessionApi } from '../api/services';
import {
  Badge,
  Card,
  EmptyState,
  ErrorBanner,
  InfoCallout,
  LoadingBlock,
} from '../components/ui/Primitives';
import { formatINR, formatLabel, formatPercent, toNumber } from '../lib/format';

export function CompareSessionsPage() {
  const [selectedIds, setSelectedIds] = useState<string[]>([]);

  const sessionsQuery = useQuery({
    queryKey: ['sessions'],
    queryFn: () => sessionApi.list(),
  });

  const compareQuery = useQuery({
    queryKey: ['sessions-compare', selectedIds],
    queryFn: () => sessionApi.compare(selectedIds),
    enabled: selectedIds.length >= 2 && selectedIds.length <= 4,
  });

  if (sessionsQuery.isLoading) {
    return <LoadingBlock label="Loading your sessions for strategy comparison..." />;
  }

  const sessions = sessionsQuery.data ?? [];

  function toggleSelection(id: string) {
    setSelectedIds((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 4) return prev;
      return [...prev, id];
    });
  }

  const comparison = compareQuery.data;
  const chartData =
    comparison?.sessions.map((s) => ({
      name: `Session #${s.session_number}`,
      cash: toNumber(s.final_cash_balance),
      revenue: toNumber(s.cumulative_revenue),
      profit: toNumber(s.net_profit),
    })) ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="border-b border-white/10 pb-5">
        <Badge variant="indigo">
          <GitCompare className="h-3.5 w-3.5" />
          <span>Replay & Strategy Comparison</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#F5F7FF]">Compare QuickBite Strategies</h1>
        <p className="mt-1 text-sm text-[#9BA9C2]">
          Select 2 to 4 compatible sessions to compare deterministic cash, revenue, profit, operations, and learning evaluations side-by-side.
        </p>
      </div>

      {sessions.length < 2 ? (
        <EmptyState
          title="At least 2 sessions required to compare"
          description="Start or replay a QuickBite session from the Scenarios page or Session Results page to compare strategies."
        />
      ) : (
        <Card className="p-5">
          <p className="text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
            Select 2–4 Sessions ({selectedIds.length} selected)
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {sessions.map((s) => {
              const checked = selectedIds.includes(s.id);
              return (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => toggleSelection(s.id)}
                  className={`rounded-lg border px-3.5 py-2 text-xs font-semibold transition-all ${
                    checked
                      ? 'border-indigo-600 bg-indigo-50 text-[#C4B5FD] ring-2 ring-indigo-600/20'
                      : 'border-white/10 bg-[#111A2E]/80 text-[#CBD5E1] hover:bg-[#0B1020]/70'
                  }`}
                >
                  Session #{s.session_number} · Turn {s.current_turn} ({formatLabel(s.status)})
                </button>
              );
            })}
          </div>
        </Card>
      )}

      {compareQuery.isLoading ? <LoadingBlock label="Computing exact Decimal strategy deltas..." /> : null}
      {compareQuery.error ? <ErrorBanner error={compareQuery.error} /> : null}

      {comparison ? (
        <>
          <InfoCallout title="Educational Simulation Disclaimer">{comparison.disclaimer}</InfoCallout>

          <Card className="p-6">
            <h2 className="text-base font-semibold text-[#F5F7FF]">Financial Comparison</h2>
            <div className="mt-4 h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip formatter={(v: number) => formatINR(v)} />
                  <Legend />
                  <Bar dataKey="cash" name="Final Cash" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="revenue" name="Revenue" fill="#10b981" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="profit" name="Net Profit" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <Card className="overflow-x-auto p-6">
            <h2 className="mb-4 text-base font-semibold text-[#F5F7FF]">Side-by-Side Metrics</h2>
            <table className="w-full text-left text-sm">
              <thead className="border-b border-white/10 text-xs uppercase text-[#9BA9C2]">
                <tr>
                  <th className="py-2 pr-4">Session</th>
                  <th className="py-2 pr-4">Final Cash</th>
                  <th className="py-2 pr-4">Revenue</th>
                  <th className="py-2 pr-4">Orders</th>
                  <th className="py-2 pr-4">Decisions / Campaigns / Crises</th>
                  <th className="py-2">Avg Eval</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/10">
                {comparison.sessions.map((s) => (
                  <tr key={s.session_id}>
                    <td className="py-2.5 pr-4 font-bold text-[#F5F7FF]">#{s.session_number}</td>
                    <td className="py-2.5 pr-4 tabular-nums">{formatINR(s.final_cash_balance)}</td>
                    <td className="py-2.5 pr-4 tabular-nums">{formatINR(s.cumulative_revenue)}</td>
                    <td className="py-2.5 pr-4 tabular-nums">{s.total_orders}</td>
                    <td className="py-2.5 pr-4 text-xs text-[#9BA9C2]">
                      {s.decisions_count} / {s.campaigns_launched} / {s.crises_responded}
                    </td>
                    <td className="py-2.5 tabular-nums">
                      {s.average_evaluation_score !== null ? `${s.average_evaluation_score}/100` : 'Unassessed'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>

          {comparison.deltas_vs_baseline.map((delta) => (
            <Card key={delta.compared_session_id} className="p-5">
              <h3 className="text-sm font-bold text-[#F5F7FF]">Deltas vs. Baseline Session</h3>
              <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {Object.entries(delta.financial_deltas).map(([key, md]) => (
                  <div key={key} className="rounded-lg bg-[#0B1020]/70 p-3 text-xs ring-1 ring-white/10">
                    <p className="font-semibold text-[#9BA9C2]">{formatLabel(key)}</p>
                    <p className="mt-1 text-sm font-bold text-[#F5F7FF] tabular-nums">
                      {toNumber(md.absolute_diff) >= 0 ? '+' : ''}
                      {formatINR(md.absolute_diff)}
                    </p>
                    <p className="text-[11px] text-[#9BA9C2]">
                      Change: {md.percent_change !== null ? formatPercent(md.percent_change) : 'N/A (zero baseline)'}
                    </p>
                  </div>
                ))}
              </div>
              {delta.strategy_notes.length > 0 ? (
                <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-[#CBD5E1]">
                  {delta.strategy_notes.map((n, i) => (
                    <li key={i}>{n}</li>
                  ))}
                </ul>
              ) : null}
            </Card>
          ))}
        </>
      ) : null}
    </div>
  );
}
