import { useMemo, useState } from 'react';
import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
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
import { CheckCircle2, Megaphone, Rocket, Save } from 'lucide-react';
import { marketingApi } from '../api/services';
import {
  Badge,
  Card,
  ErrorBanner,
  LoadingBlock,
  MetricTile,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatINR, formatLabel, formatPercent, makeIdempotencyKey, toNumber } from '../lib/format';
import type { BudgetValidationResponse, CampaignLaunchResponse, CampaignObjective } from '../types/api';

const MAX_CAMPAIGN_BUDGET = 100000;

export function MarketingArenaPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();

  const [name, setName] = useState('Bengaluru Growth Sprint');
  const [objective, setObjective] = useState<CampaignObjective>('acquisition');
  const [audienceSlug, setAudienceSlug] = useState('');
  const [allocationsMap, setAllocationsMap] = useState<Record<string, number>>({});
  const [editingDraftId, setEditingDraftId] = useState<string | null>(null);
  const [validation, setValidation] = useState<BudgetValidationResponse | null>(null);
  const [launchResult, setLaunchResult] = useState<CampaignLaunchResponse | null>(null);
  const [statusNotice, setStatusNotice] = useState<string | null>(null);

  const audiencesQuery = useQuery({
    queryKey: ['marketing-audiences'],
    queryFn: () => marketingApi.listAudiences(),
  });

  const channelsQuery = useQuery({
    queryKey: ['marketing-channels'],
    queryFn: () => marketingApi.listChannels(),
  });

  const campaignsQuery = useQuery({
    queryKey: ['marketing-campaigns', sessionId],
    queryFn: () => marketingApi.listCampaigns(sessionId!),
    enabled: Boolean(sessionId),
  });

  const audiences = audiencesQuery.data ?? [];
  const channels = channelsQuery.data ?? [];
  const campaigns = campaignsQuery.data ?? [];

  const effectiveAudience = audienceSlug || audiences[0]?.slug || '';

  const activeAllocations = useMemo(
    () =>
      Object.entries(allocationsMap)
        .filter(([, amt]) => amt > 0)
        .map(([channel, allocated_amount]) => ({ channel, allocated_amount })),
    [allocationsMap],
  );

  const totalAllocated = activeAllocations.reduce((sum, item) => sum + item.allocated_amount, 0);

  const validateMutation = useMutation({
    mutationFn: () =>
      marketingApi.validateBudget(sessionId!, {
        objective,
        audience_slug: effectiveAudience,
        total_budget: MAX_CAMPAIGN_BUDGET,
        allocations: activeAllocations,
      }),
    onSuccess: (res) => setValidation(res),
  });

  const saveDraftMutation = useMutation({
    mutationFn: () =>
      editingDraftId
        ? marketingApi.updateDraft(editingDraftId, {
            name: name.trim(),
            objective,
            audience_slug: effectiveAudience,
            total_budget: MAX_CAMPAIGN_BUDGET,
            allocations: activeAllocations,
          })
        : marketingApi.createCampaign(sessionId!, {
            name: name.trim(),
            objective,
            audience_slug: effectiveAudience,
            total_budget: MAX_CAMPAIGN_BUDGET,
            allocations: activeAllocations,
          }),
    onSuccess: async (camp) => {
      setEditingDraftId(camp.id);
      setStatusNotice(`Draft campaign "${camp.name}" persisted to PostgreSQL.`);
      await queryClient.invalidateQueries({ queryKey: ['marketing-campaigns', sessionId] });
    },
  });

  const launchMutation = useMutation({
    mutationFn: async (campaignId: string) =>
      marketingApi.launchCampaign(campaignId, {
        idempotency_key: makeIdempotencyKey('launch'),
        rationale: `Launched ${objective} campaign targeting ${effectiveAudience}`,
      }),
    onSuccess: async (res) => {
      setLaunchResult(res);
      setEditingDraftId(null);
      setStatusNotice(`Campaign "${res.campaign.name}" launched and integrated into QuickBite simulation!`);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['marketing-campaigns', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['session', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['state', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['snapshots', sessionId] }),
      ]);
    },
  });

  if (audiencesQuery.isLoading || channelsQuery.isLoading || campaignsQuery.isLoading) {
    return <LoadingBlock label="Loading Marketing Arena audiences, channels, and campaigns..." />;
  }

  const err = audiencesQuery.error || channelsQuery.error || campaignsQuery.error;
  if (err) {
    return <ErrorBanner error={err} />;
  }

  const latestPerf = launchResult?.performance ?? campaigns.find((c) => c.execution_result)?.execution_result ?? null;
  const latestChannels =
    launchResult?.channels ?? campaigns.find((c) => c.execution_result)?.allocations ?? [];

  const channelChartData = latestChannels.map((ch) => ({
    channel: formatLabel(ch.channel),
    spend: toNumber(ch.allocated_amount),
    revenue: toNumber(ch.actual_revenue),
    conversions: ch.actual_conversions,
  }));

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="border-b border-slate-200 pb-5">
        <Badge variant="indigo">
          <Megaphone className="h-3.5 w-3.5" />
          <span>Marketing Arena · ₹1,00,000 Campaign Budget</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-slate-900">Plan & Launch QuickBite Marketing Campaign</h1>
        <p className="mt-1 text-sm text-slate-600">
          Select your target audience, allocate up to ₹1,00,000 across channels, preview deterministic estimates, and launch directly into QuickBite&apos;s simulation engine.
        </p>
      </div>

      {statusNotice ? <SuccessBanner message={statusNotice} /> : null}
      {validateMutation.error ? <ErrorBanner error={validateMutation.error} /> : null}
      {saveDraftMutation.error ? <ErrorBanner error={saveDraftMutation.error} /> : null}
      {launchMutation.error ? <ErrorBanner error={launchMutation.error} /> : null}

      {/* Campaign Builder */}
      <Card className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-semibold text-slate-900">
            {editingDraftId ? 'Edit Draft Campaign' : 'Create New Campaign'}
          </h2>
          <div className="text-xs font-semibold">
            Allocated:{' '}
            <span className={totalAllocated > MAX_CAMPAIGN_BUDGET ? 'text-rose-600' : 'text-indigo-700'}>
              {formatINR(totalAllocated)}
            </span>{' '}
            / {formatINR(MAX_CAMPAIGN_BUDGET)}
          </div>
        </div>

        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="camp-name" className="block text-xs font-semibold uppercase text-slate-600">
              Campaign Name
            </label>
            <input
              id="camp-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="camp-obj" className="block text-xs font-semibold uppercase text-slate-600">
              Objective
            </label>
            <select
              id="camp-obj"
              value={objective}
              onChange={(e) => setObjective(e.target.value as CampaignObjective)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="acquisition">Customer Acquisition</option>
              <option value="awareness">Brand Awareness</option>
              <option value="retention">Customer Retention</option>
              <option value="reactivation">Reactivation</option>
              <option value="crisis_recovery">Crisis Recovery</option>
            </select>
          </div>
          <div>
            <label htmlFor="camp-aud" className="block text-xs font-semibold uppercase text-slate-600">
              Target Audience
            </label>
            <select
              id="camp-aud"
              value={effectiveAudience}
              onChange={(e) => setAudienceSlug(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {audiences.map((a) => (
                <option key={a.id} value={a.slug}>
                  {a.name} (AOV {formatINR(a.avg_order_value)})
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Channel Allocations */}
        <div className="mt-5">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
            Channel Budget Allocations (INR)
          </p>
          <div className="mt-2 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {channels.map((ch) => (
              <div key={ch.id} className="rounded-xl border border-slate-200 p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-slate-900">{ch.name}</span>
                  <span className="text-[11px] text-slate-500">CPM {formatINR(ch.cpm_inr)}</span>
                </div>
                <p className="mt-1 text-xs text-slate-500 line-clamp-2">{ch.description}</p>
                <input
                  aria-label={`${ch.name} allocation`}
                  type="number"
                  min={0}
                  max={MAX_CAMPAIGN_BUDGET}
                  step={5000}
                  value={allocationsMap[ch.slug] ?? 0}
                  onChange={(e) =>
                    setAllocationsMap((prev) => ({
                      ...prev,
                      [ch.slug]: Math.max(0, Number(e.target.value) || 0),
                    }))
                  }
                  className="mt-2.5 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm tabular-nums"
                />
              </div>
            ))}
          </div>
        </div>

        <div className="mt-5 flex flex-wrap gap-3">
          <button
            type="button"
            disabled={activeAllocations.length === 0 || validateMutation.isPending}
            onClick={() => validateMutation.mutate()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50 disabled:opacity-50"
          >
            <CheckCircle2 className="h-4 w-4 text-indigo-600" />
            <span>{validateMutation.isPending ? 'Validating...' : 'Validate Budget & Preview Estimates'}</span>
          </button>

          <button
            type="button"
            disabled={activeAllocations.length === 0 || saveDraftMutation.isPending}
            onClick={() => {
              setStatusNotice(null);
              saveDraftMutation.mutate();
            }}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            <Save className="h-4 w-4" />
            <span>{saveDraftMutation.isPending ? 'Saving Draft...' : 'Save Campaign Draft'}</span>
          </button>
        </div>

        {/* Backend Budget Validation Preview */}
        {validation ? (
          <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <Badge variant={validation.is_valid ? 'emerald' : 'rose'}>
                {validation.is_valid ? 'Valid Allocation (Pre-Launch Estimate)' : 'Validation Errors'}
              </Badge>
              <span className="text-xs text-slate-600">
                Available cash: {formatINR(validation.available_business_cash)} · Remaining budget:{' '}
                {formatINR(validation.remaining_budget)}
              </span>
            </div>
            {validation.errors.length > 0 ? (
              <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-rose-700">
                {validation.errors.map((e, i) => (
                  <li key={i}>{e}</li>
                ))}
              </ul>
            ) : (
              <div className="mt-3 grid gap-2 sm:grid-cols-3">
                {validation.channel_estimates.map((ce) => (
                  <div key={ce.channel} className="rounded-lg bg-white p-3 text-xs ring-1 ring-slate-200">
                    <p className="font-semibold text-slate-900">{ce.channel_name}</p>
                    <p className="mt-1 text-slate-600">
                      Est. Reach: {ce.estimated_reach.toLocaleString()} · Conversions: {ce.estimated_conversions}
                    </p>
                    <p className="text-slate-600">
                      Est. Demand: {ce.estimated_demand_orders} orders · Est. CAC:{' '}
                      {ce.estimated_cac ? formatINR(ce.estimated_cac) : 'N/A'}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        ) : null}
      </Card>

      {/* Latest Launched Campaign Performance */}
      {latestPerf ? (
        <Card className="p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-semibold text-slate-900">Actual Simulated Campaign Performance</h2>
              <p className="text-xs text-slate-500">
                Executed on Turn {latestPerf.executed_turn} · Capacity constrained:{' '}
                {latestPerf.capacity_constrained ? 'Yes (unfulfilled demand occurred)' : 'No'}
              </p>
            </div>
            <Badge variant="emerald">Authoritative Simulation Result</Badge>
          </div>

          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <MetricTile label="Total Spent" value={formatINR(latestPerf.total_spent)} />
            <MetricTile
              label="Attributable Revenue"
              value={formatINR(latestPerf.attributable_revenue)}
              subtext={`Marketing ROI: ${formatPercent(latestPerf.marketing_roi)}`}
              tone={toNumber(latestPerf.marketing_roi) >= 0 ? 'positive' : 'danger'}
            />
            <MetricTile
              label="Customers Acquired"
              value={`${latestPerf.customers_acquired}`}
              subtext={`Blended CAC: ${formatINR(latestPerf.blended_cac)}`}
            />
            <MetricTile
              label="Orders Fulfilled"
              value={`${latestPerf.orders_fulfilled} / ${latestPerf.demand_generated}`}
              subtext={
                latestPerf.unfulfilled_orders > 0
                  ? `${latestPerf.unfulfilled_orders} unfulfilled due to delivery capacity`
                  : 'All campaign demand fulfilled'
              }
              tone={latestPerf.unfulfilled_orders > 0 ? 'warning' : 'positive'}
            />
          </div>

          {channelChartData.length > 0 ? (
            <div className="mt-6 h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={channelChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="channel" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="spend" name="Spend (INR)" fill="#6366f1" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="revenue" name="Actual Revenue (INR)" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : null}
        </Card>
      ) : null}

      {/* Session Campaigns List */}
      <Card className="p-6">
        <h2 className="text-lg font-semibold text-slate-900">Session Campaigns ({campaigns.length})</h2>
        <div className="mt-4 space-y-3">
          {campaigns.length === 0 ? (
            <p className="text-sm text-slate-500">No campaigns saved yet for this session.</p>
          ) : (
            campaigns.map((camp) => (
              <div
                key={camp.id}
                className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 p-4 sm:flex-row sm:items-center"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-slate-900">{camp.name}</span>
                    <Badge variant={camp.status === 'draft' ? 'amber' : 'emerald'}>
                      {formatLabel(camp.status)}
                    </Badge>
                  </div>
                  <p className="mt-1 text-xs text-slate-600">
                    Audience: {formatLabel(camp.target_segment)} · Objective: {formatLabel(camp.objective)} · Allocated:{' '}
                    {formatINR(camp.total_allocated)}
                  </p>
                </div>
                {camp.status === 'draft' ? (
                  <button
                    type="button"
                    disabled={launchMutation.isPending}
                    onClick={() => {
                      setStatusNotice(null);
                      launchMutation.mutate(camp.id);
                    }}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
                  >
                    <Rocket className="h-3.5 w-3.5" />
                    <span>{launchMutation.isPending ? 'Launching...' : 'Launch Campaign'}</span>
                  </button>
                ) : null}
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
}
