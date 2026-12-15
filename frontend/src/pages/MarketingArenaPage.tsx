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
import { CheckCircle2, Edit3, Megaphone, Rocket, Save } from 'lucide-react';
import { marketingApi } from '../api/services';
import { MiniatureDepartmentScene } from '../components/three/environments/MiniatureDepartmentScene';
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
import { formatINR, formatLabel, formatPercent, makeIdempotencyKey, toNumber } from '../lib/format';
import type {
  BudgetValidationResponse,
  CampaignDetail,
  CampaignLaunchResponse,
  CampaignObjective,
} from '../types/api';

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
      setStatusNotice(
        `Draft campaign "${camp.name}" ${editingDraftId ? 'updated' : 'saved'} in PostgreSQL.`,
      );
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

  function loadDraftIntoEditor(camp: CampaignDetail) {
    setEditingDraftId(camp.id);
    setName(camp.name);
    setObjective(camp.objective as CampaignObjective);
    setAudienceSlug(camp.target_segment);
    const nextMap: Record<string, number> = {};
    for (const alloc of camp.allocations) {
      nextMap[alloc.channel] = toNumber(alloc.allocated_amount);
    }
    setAllocationsMap(nextMap);
    setStatusNotice(`Editing draft "${camp.name}". Save changes or launch when ready.`);
  }

  if (audiencesQuery.isLoading || channelsQuery.isLoading || campaignsQuery.isLoading) {
    return <LoadingBlock label="Loading Marketing Arena control room..." />;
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
  }));

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="border-b border-[#C9E4DE] pb-5">
        <Badge variant="teal">
          <Megaphone className="h-3.5 w-3.5" />
          <span>Marketing Control Room · ₹1,00,000 Budget</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">Plan, Edit &amp; Launch Campaigns</h1>
        <p className="mt-1 text-sm text-[#6F8582]">
          Allocate up to ₹1,00,000 across your startup channels, validate deterministic estimates, save/edit drafts, and launch directly into the simulation engine.
        </p>
      </div>

      <MiniatureDepartmentScene
        department="marketing"
        title="Marketing Creative Studio · Live Miniature"
        metrics={[
          `Campaign Budget: ₹1,00,000`,
          `Allocated: ${formatINR(totalAllocated)}`,
          `Active Channels: ${activeAllocations.length}`,
          `Persisted Campaigns: ${campaigns.length}`,
        ]}
        accentColor="#12B8AE"
        height={210}
      />

      {statusNotice ? <SuccessBanner message={statusNotice} /> : null}
      {validateMutation.error ? <ErrorBanner error={validateMutation.error} /> : null}
      {saveDraftMutation.error ? <ErrorBanner error={saveDraftMutation.error} /> : null}
      {launchMutation.error ? <ErrorBanner error={launchMutation.error} /> : null}

      <GlassPanel elevated className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-semibold text-[#172C2B]">
              {editingDraftId ? 'Edit Draft Campaign' : 'Create New Campaign'}
            </h2>
            {editingDraftId ? (
              <button
                type="button"
                onClick={() => setEditingDraftId(null)}
                className="text-xs font-semibold text-[#6F8582] hover:text-[#172C2B]"
              >
                (Start fresh)
              </button>
            ) : null}
          </div>
          <div className="text-xs font-semibold text-[#6F8582]">
            Allocated:{' '}
            <span className={totalAllocated > MAX_CAMPAIGN_BUDGET ? 'text-[#F43F5E]' : 'text-[#087F80]'}>
              {formatINR(totalAllocated)}
            </span>{' '}
            / {formatINR(MAX_CAMPAIGN_BUDGET)}
          </div>
        </div>

        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="camp-name" className="block text-xs font-semibold uppercase text-[#6F8582]">
              Campaign Name
            </label>
            <input
              id="camp-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="camp-obj" className="block text-xs font-semibold uppercase text-[#6F8582]">
              Objective
            </label>
            <select
              id="camp-obj"
              value={objective}
              onChange={(e) => setObjective(e.target.value as CampaignObjective)}
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
            >
              <option value="acquisition">Customer Acquisition</option>
              <option value="awareness">Brand Awareness</option>
              <option value="retention">Customer Retention</option>
              <option value="reactivation">Reactivation</option>
              <option value="crisis_recovery">Crisis Recovery</option>
            </select>
          </div>
          <div>
            <label htmlFor="camp-aud" className="block text-xs font-semibold uppercase text-[#6F8582]">
              Target Audience
            </label>
            <select
              id="camp-aud"
              value={effectiveAudience}
              onChange={(e) => setAudienceSlug(e.target.value)}
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
            >
              {audiences.map((a) => (
                <option key={a.id} value={a.slug}>
                  {a.name} (AOV {formatINR(a.avg_order_value)})
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-5">
          <p className="text-xs font-semibold uppercase tracking-wide text-[#6F8582]">
            Channel Budget Allocations (INR)
          </p>
          <div className="mt-2 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {channels.map((ch) => (
              <div key={ch.id} className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-[#172C2B]">{ch.name}</span>
                  <span className="text-[11px] text-[#087F80]">CPM {formatINR(ch.cpm_inr)}</span>
                </div>
                <p className="mt-1 text-xs text-[#6F8582] line-clamp-2">{ch.description}</p>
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
                  className="mt-2.5 w-full rounded-xl border px-3 py-1.5 text-sm tabular-nums"
                />
              </div>
            ))}
          </div>
        </div>

        <div className="mt-5 flex flex-wrap gap-3">
          <GlowButton
            type="button"
            variant="secondary"
            disabled={activeAllocations.length === 0 || validateMutation.isPending}
            onClick={() => validateMutation.mutate()}
          >
            <CheckCircle2 className="h-4 w-4" />
            <span>{validateMutation.isPending ? 'Validating...' : 'Validate Budget & Preview'}</span>
          </GlowButton>

          <GlowButton
            type="button"
            variant="primary"
            disabled={activeAllocations.length === 0 || saveDraftMutation.isPending}
            onClick={() => {
              setStatusNotice(null);
              saveDraftMutation.mutate();
            }}
          >
            <Save className="h-4 w-4" />
            <span>
              {saveDraftMutation.isPending
                ? 'Saving Draft...'
                : editingDraftId
                  ? 'Update Draft Campaign'
                  : 'Save Campaign Draft'}
            </span>
          </GlowButton>
        </div>

        {validation ? (
          <div className="mt-5 rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <Badge variant={validation.is_valid ? 'emerald' : 'rose'}>
                {validation.is_valid ? 'Valid Allocation (Pre-Launch Estimate)' : 'Validation Errors'}
              </Badge>
              <span className="text-xs text-[#6F8582]">
                Available cash: {formatINR(validation.available_business_cash)} · Remaining budget:{' '}
                {formatINR(validation.remaining_budget)}
              </span>
            </div>
            {validation.errors.length > 0 ? (
              <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-[#F43F5E]">
                {validation.errors.map((e, i) => (
                  <li key={i}>{e}</li>
                ))}
              </ul>
            ) : (
              <div className="mt-3 grid gap-2 sm:grid-cols-3">
                {validation.channel_estimates.map((ce) => (
                  <div key={ce.channel} className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-3 text-xs">
                    <p className="font-semibold text-[#172C2B]">{ce.channel_name}</p>
                    <p className="mt-1 text-[#6F8582]">
                      Est. Reach: {ce.estimated_reach.toLocaleString()} · Conversions: {ce.estimated_conversions}
                    </p>
                    <p className="text-[#6F8582]">
                      Est. Demand: {ce.estimated_demand_orders} orders · CAC:{' '}
                      {ce.estimated_cac ? formatINR(ce.estimated_cac) : 'N/A'}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        ) : null}
      </GlassPanel>

      {latestPerf ? (
        <ChartPanel
          title="Actual Simulated Campaign Performance"
          subtitle={`Executed on Turn ${latestPerf.executed_turn} · Capacity constrained: ${
            latestPerf.capacity_constrained ? 'Yes' : 'No'
          }`}
          badge={<Badge variant="emerald">Authoritative Simulation Result</Badge>}
        >
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <MetricTile label="Total Spent" value={formatINR(latestPerf.total_spent)} />
            <MetricTile
              label="Attributable Revenue"
              value={formatINR(latestPerf.attributable_revenue)}
              subtext={`ROI: ${formatPercent(latestPerf.marketing_roi)}`}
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
                  ? `${latestPerf.unfulfilled_orders} unfulfilled`
                  : '100% fulfilled'
              }
              tone={latestPerf.unfulfilled_orders > 0 ? 'warning' : 'positive'}
            />
          </div>

          {channelChartData.length > 0 ? (
            <div className="mt-6 h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={channelChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="channel" stroke="#6F8582" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#6F8582" tick={{ fontSize: 11 }} />
                  <Tooltip
                    formatter={(v: number) => formatINR(v)}
                    contentStyle={{ backgroundColor: '#FFFFFF', borderColor: 'rgba(139,124,255,0.4)', borderRadius: 12 }}
                  />
                  <Legend />
                  <Bar dataKey="spend" name="Spend (INR)" fill="#087F80" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="revenue" name="Actual Revenue (INR)" fill="#087F80" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : null}
        </ChartPanel>
      ) : null}

      <GlassPanel className="p-6">
        <h2 className="text-lg font-semibold text-[#172C2B]">Session Campaigns ({campaigns.length})</h2>
        <div className="mt-4 space-y-3">
          {campaigns.length === 0 ? (
            <p className="text-sm text-[#6F8582]">No campaigns saved yet for this session.</p>
          ) : (
            campaigns.map((camp) => (
              <div
                key={camp.id}
                className="flex flex-col justify-between gap-3 rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-4 sm:flex-row sm:items-center"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-[#172C2B]">{camp.name}</span>
                    <Badge variant={camp.status === 'draft' ? 'amber' : 'emerald'}>
                      {formatLabel(camp.status)}
                    </Badge>
                  </div>
                  <p className="mt-1 text-xs text-[#6F8582]">
                    Audience: {formatLabel(camp.target_segment)} · Objective: {formatLabel(camp.objective)} · Allocated:{' '}
                    {formatINR(camp.total_allocated)}
                  </p>
                </div>
                {camp.status === 'draft' ? (
                  <div className="flex flex-wrap gap-2">
                    <GlowButton
                      type="button"
                      variant="ghost"
                      onClick={() => loadDraftIntoEditor(camp)}
                      className="px-3 py-1.5 text-xs"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                      <span>Edit Draft</span>
                    </GlowButton>
                    <GlowButton
                      type="button"
                      variant="primary"
                      disabled={launchMutation.isPending}
                      onClick={() => {
                        setStatusNotice(null);
                        launchMutation.mutate(camp.id);
                      }}
                      className="px-3 py-1.5 text-xs"
                    >
                      <Rocket className="h-3.5 w-3.5" />
                      <span>{launchMutation.isPending ? 'Launching...' : 'Launch Campaign'}</span>
                    </GlowButton>
                  </div>
                ) : null}
              </div>
            ))
          )}
        </div>
      </GlassPanel>
    </div>
  );
}
