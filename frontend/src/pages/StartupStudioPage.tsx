import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Edit3, Rocket, Sparkles } from 'lucide-react';
import { startupApi, type StartupDetail } from '../api/startups';
import { MiniatureDepartmentScene } from '../components/three/environments/MiniatureDepartmentScene';
import {
  Badge,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  InfoCallout,
  LoadingBlock,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatINR } from '../lib/format';

export function StartupStudioPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const industriesQuery = useQuery({
    queryKey: ['industries'],
    queryFn: startupApi.listIndustries,
  });

  const [name, setName] = useState('');
  const [industry, setIndustry] = useState('SaaS');
  const [industryCode, setIndustryCode] = useState('saas');
  const [businessModelType, setBusinessModelType] = useState('subscription');
  const [geographicMarket, setGeographicMarket] = useState('Bengaluru, India');
  const [initialCapital, setInitialCapital] = useState('800000');
  const [ideaSummary, setIdeaSummary] = useState('');
  const [problemStatement, setProblemStatement] = useState('');
  const [targetCustomers, setTargetCustomers] = useState('');
  const [proposedSolution, setProposedSolution] = useState('');

  const [draft, setDraft] = useState<StartupDetail | null>(null);
  const [editCapital, setEditCapital] = useState('');
  const [editValueProp, setEditValueProp] = useState('');
  const [notice, setNotice] = useState<string | null>(null);

  const analyzeMutation = useMutation({
    mutationFn: startupApi.analyzeIdea,
    onSuccess: (res) => {
      setDraft(res);
      setEditCapital(String(res.startup.initial_capital));
      setEditValueProp(res.business_model?.value_proposition ?? '');
      setNotice('AI Business Model draft generated. Review, edit assumptions, and explicitly approve before launch.');
      void queryClient.invalidateQueries({ queryKey: ['startups'] });
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ startupId, capital, valueProp }: { startupId: string; capital: number; valueProp: string }) =>
      startupApi.updateConfig(startupId, {
        initial_capital: capital,
        value_proposition: valueProp,
      }),
    onSuccess: (res) => {
      setDraft(res);
      setNotice(`Draft configuration saved (Revision ${res.business_model?.revision_number ?? 1}).`);
      void queryClient.invalidateQueries({ queryKey: ['startups'] });
    },
  });

  const approveMutation = useMutation({
    mutationFn: (startupId: string) => startupApi.approveAndLaunch(startupId),
    onSuccess: async (res) => {
      await queryClient.invalidateQueries({ queryKey: ['startups'] });
      await queryClient.invalidateQueries({ queryKey: ['sessions'] });
      navigate(`/sessions/${res.session_id}/hub`);
    },
  });

  function handleAnalyze(e: React.FormEvent) {
    e.preventDefault();
    setNotice(null);
    analyzeMutation.mutate({
      name: name.trim(),
      idea_summary: ideaSummary.trim(),
      problem_statement: problemStatement.trim() || undefined,
      target_customers: targetCustomers.trim() || undefined,
      proposed_solution: proposedSolution.trim() || undefined,
      industry: industry.trim(),
      industry_code: industryCode,
      business_model_type: businessModelType,
      geographic_market: geographicMarket.trim() || 'India',
      initial_capital: Number(initialCapital) || 500000,
    });
  }

  if (industriesQuery.isLoading) {
    return <LoadingBlock label="Loading reusable industry configurations..." />;
  }

  const industries = industriesQuery.data ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="border-b border-[#C9E4DE] pb-5">
        <Badge variant="indigo">
          <Sparkles className="h-3.5 w-3.5" />
          <span>Startup Idea Studio — Any Industry</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">Build Your Own Startup</h1>
        <p className="mt-1 max-w-3xl text-sm text-[#6F8582]">
          Submit your startup idea in SaaS, FinTech, EdTech, E-commerce, AgriTech, FoodTech, or any custom industry.
          Gemini generates an editable Business Model Canvas separating your facts from AI assumptions—nothing launches
          until you explicitly approve it.
        </p>
      </div>

      {notice ? <SuccessBanner message={notice} /> : null}
      {analyzeMutation.error ? <ErrorBanner error={analyzeMutation.error} /> : null}
      {updateMutation.error ? <ErrorBanner error={updateMutation.error} /> : null}
      {approveMutation.error ? <ErrorBanner error={approveMutation.error} /> : null}

      {!draft ? (
        <div className="space-y-5">
          <MiniatureDepartmentScene
            department="studio"
            industryCode={industryCode}
            title={`${name.trim() || 'Founder Planning Studio'} · ${industry || industryCode.toUpperCase()}`}
            metrics={[
              `Industry: ${industry || industryCode}`,
              `Model: ${businessModelType}`,
              `Seed Capital: ₹${Number(initialCapital || 0).toLocaleString('en-IN')}`,
              'Status: Founder Blueprint',
            ]}
            accentColor="#12B8AE"
            height={210}
          />
          <GlassPanel elevated className="p-6">
          <form onSubmit={handleAnalyze} className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              <label className="block space-y-1 text-xs">
                <span className="font-semibold text-[#172C2B]">Startup Name *</span>
                <input
                  required
                  minLength={2}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g., LedgerPulse Cloud"
                  className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3.5 py-2.5 text-sm text-[#172C2B]"
                />
              </label>

              <label className="block space-y-1 text-xs">
                <span className="font-semibold text-[#172C2B]">Industry Simulation Template *</span>
                <select
                  value={industryCode}
                  onChange={(e) => {
                    const code = e.target.value;
                    setIndustryCode(code);
                    const found = industries.find((i) => i.code === code);
                    if (found) setIndustry(found.name);
                  }}
                  className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3.5 py-2.5 text-sm text-[#172C2B]"
                >
                  {industries.map((ind) => (
                    <option key={ind.code} value={ind.code}>
                      {ind.name} ({ind.revenue_model})
                    </option>
                  ))}
                </select>
              </label>

              <label className="block space-y-1 text-xs">
                <span className="font-semibold text-[#172C2B]">Business Model Type</span>
                <select
                  value={businessModelType}
                  onChange={(e) => setBusinessModelType(e.target.value)}
                  className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3.5 py-2.5 text-sm text-[#172C2B]"
                >
                  <option value="subscription">Subscription</option>
                  <option value="transaction">Transaction-based</option>
                  <option value="marketplace">Marketplace</option>
                  <option value="product_sales">Product Sales</option>
                  <option value="freemium">Freemium</option>
                  <option value="service_fees">Service Fees</option>
                  <option value="hybrid">Hybrid</option>
                </select>
              </label>

              <label className="block space-y-1 text-xs">
                <span className="font-semibold text-[#172C2B]">Initial Seed Capital (₹ INR) *</span>
                <input
                  type="number"
                  required
                  min={50000}
                  max={100000000}
                  step={10000}
                  value={initialCapital}
                  onChange={(e) => setInitialCapital(e.target.value)}
                  className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3.5 py-2.5 text-sm text-[#172C2B]"
                />
              </label>

              <label className="block space-y-1 text-xs">
                <span className="font-semibold text-[#172C2B]">Geographic Market</span>
                <input
                  value={geographicMarket}
                  onChange={(e) => setGeographicMarket(e.target.value)}
                  placeholder="e.g., Bengaluru, India"
                  className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3.5 py-2.5 text-sm text-[#172C2B]"
                />
              </label>

              <label className="block space-y-1 text-xs">
                <span className="font-semibold text-[#172C2B]">Target Customers (Optional)</span>
                <input
                  value={targetCustomers}
                  onChange={(e) => setTargetCustomers(e.target.value)}
                  placeholder="e.g., Indian SME finance teams"
                  className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3.5 py-2.5 text-sm text-[#172C2B]"
                />
              </label>
            </div>

            <label className="block space-y-1 text-xs">
              <span className="font-semibold text-[#172C2B]">Startup Idea Summary * (min 15 chars)</span>
              <textarea
                required
                minLength={15}
                rows={3}
                value={ideaSummary}
                onChange={(e) => setIdeaSummary(e.target.value)}
                placeholder="Describe what your startup builds, who it serves, and how it creates value..."
                className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3.5 py-2.5 text-sm text-[#172C2B]"
              />
            </label>

            <div className="grid gap-4 md:grid-cols-2">
              <label className="block space-y-1 text-xs">
                <span className="font-semibold text-[#172C2B]">Problem Being Solved (Optional)</span>
                <textarea
                  rows={2}
                  value={problemStatement}
                  onChange={(e) => setProblemStatement(e.target.value)}
                  placeholder="What pain point exists today?"
                  className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3.5 py-2.5 text-sm text-[#172C2B]"
                />
              </label>
              <label className="block space-y-1 text-xs">
                <span className="font-semibold text-[#172C2B]">Proposed Solution / Revenue Notes (Optional)</span>
                <textarea
                  rows={2}
                  value={proposedSolution}
                  onChange={(e) => setProposedSolution(e.target.value)}
                  placeholder="How does your product solve it and charge customers?"
                  className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3.5 py-2.5 text-sm text-[#172C2B]"
                />
              </label>
            </div>

            <div className="flex justify-end pt-2">
              <GlowButton type="submit" disabled={analyzeMutation.isPending}>
                <Sparkles className="h-4 w-4" />
                <span>{analyzeMutation.isPending ? 'Analyzing Idea & Generating Canvas...' : 'Generate Business Model Draft'}</span>
              </GlowButton>
            </div>
          </form>
          </GlassPanel>
        </div>
      ) : (
        <div className="space-y-6">
          <InfoCallout title="User Review & Approval Required">
            This startup is currently a <strong>DRAFT</strong> ({draft.startup.revenue_model}). Review the Business
            Model Canvas below, adjust your capital or value proposition if desired, and click{' '}
            <strong>Approve &amp; Launch Playable Startup</strong> to initialize your independent simulation session.
          </InfoCallout>

          <GlassPanel elevated className="space-y-5 p-6">
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
              <div>
                <Badge variant="amber">Draft · Pending Founder Approval</Badge>
                <h2 className="mt-2 text-xl font-bold text-[#172C2B]">{draft.startup.name}</h2>
                <p className="mt-1 text-sm text-[#6F8582]">{draft.startup.tagline}</p>
                <p className="mt-1 text-xs text-[#087F80]">
                  Industry: {draft.industry_config.name} · Seed Capital: {formatINR(draft.startup.initial_capital)}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <GlowButton type="button" variant="secondary" onClick={() => setDraft(null)}>
                  Start Over
                </GlowButton>
                <GlowButton
                  type="button"
                  disabled={approveMutation.isPending}
                  onClick={() => approveMutation.mutate(draft.startup.id)}
                >
                  <Rocket className="h-4 w-4" />
                  <span>{approveMutation.isPending ? 'Launching...' : 'Approve & Launch Playable Startup'}</span>
                </GlowButton>
              </div>
            </div>

            {/* Editable Controls */}
            <div className="grid gap-4 border-t border-[#C9E4DE] pt-4 md:grid-cols-3">
              <label className="block space-y-1 text-xs">
                <span className="font-semibold text-[#172C2B]">Adjust Initial Capital (₹)</span>
                <input
                  type="number"
                  value={editCapital}
                  onChange={(e) => setEditCapital(e.target.value)}
                  className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-sm text-[#172C2B]"
                />
              </label>
              <label className="block space-y-1 text-xs md:col-span-2">
                <span className="font-semibold text-[#172C2B]">Edit Value Proposition</span>
                <input
                  value={editValueProp}
                  onChange={(e) => setEditValueProp(e.target.value)}
                  className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-sm text-[#172C2B]"
                />
              </label>
            </div>

            <div className="flex justify-end">
              <GlowButton
                type="button"
                variant="secondary"
                disabled={updateMutation.isPending}
                onClick={() =>
                  updateMutation.mutate({
                    startupId: draft.startup.id,
                    capital: Number(editCapital) || Number(draft.startup.initial_capital),
                    valueProp: editValueProp,
                  })
                }
              >
                <Edit3 className="h-4 w-4" />
                <span>{updateMutation.isPending ? 'Saving...' : 'Save Customizations'}</span>
              </GlowButton>
            </div>

            {/* Business Model Canvas Grid */}
            {draft.business_model ? (
              <div className="grid gap-4 border-t border-[#C9E4DE] pt-4 md:grid-cols-2 lg:grid-cols-3">
                {[
                  { title: 'Customer Segments', items: draft.business_model.customer_segments_json },
                  { title: 'Channels', items: draft.business_model.channels_json },
                  { title: 'Revenue Streams', items: draft.business_model.revenue_streams_json },
                  { title: 'Cost Structure', items: draft.business_model.cost_structure_json },
                  { title: 'Key Risks (Assumptions)', items: draft.business_model.key_risks_json },
                  { title: 'AI Recommendations & Follow-Ups', items: [...draft.business_model.ai_recommendations_json, ...draft.business_model.follow_up_questions_json] },
                ].map((sec) => (
                  <div key={sec.title} className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-4">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-[#087F80]">{sec.title}</h3>
                    <ul className="mt-2 space-y-1 text-xs text-[#172C2B]">
                      {sec.items.map((item) => (
                        <li key={item} className="flex gap-1.5">
                          <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#087F80]" />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            ) : null}
          </GlassPanel>
        </div>
      )}
    </div>
  );
}
