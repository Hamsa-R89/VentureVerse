import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Calculator, Edit3, Layers, Plus, Save, Sparkles } from 'lucide-react';
import { aiApi, frameworkApi } from '../api/services';
import { AICharacterCard } from '../components/ai/AICharacterCard';
import {
  Badge,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  LoadingBlock,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatDateTime, formatINR, formatLabel } from '../lib/format';
import type { FrameworkAnalysis, FrameworkType, LearningEvaluationSubmissionResponse } from '../types/api';

export function FrameworkWorkspacePage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<FrameworkType>('swot');
  const [editingId, setEditingId] = useState<string | null>(null);
  const [title, setTitle] = useState('QuickBite Bengaluru Framework Analysis');
  const [summaryNotes, setSummaryNotes] = useState('');
  const [savedNotice, setSavedNotice] = useState<string | null>(null);
  const [evalResult, setEvalResult] = useState<LearningEvaluationSubmissionResponse | null>(null);

  // SWOT
  const [strengths, setStrengths] = useState('Hyperlocal Bengaluru delivery speed\nStrong tech-enabled order tracking');
  const [weaknesses, setWeaknesses] = useState('Limited initial 350 orders/turn delivery capacity');
  const [opportunities, setOpportunities] = useState('Growing demand from Bengaluru working professionals');
  const [threats, setThreats] = useState('Discount wars from larger food delivery incumbents');

  // Customer Segmentation
  const [segments, setSegments] = useState([
    {
      name: 'Working Professionals',
      needs: 'Reliable 30-min weekday lunch delivery',
      value_proposition: 'On-time curated office meal combos',
      primary_channel: 'search_ads',
    },
    {
      name: 'College Students',
      needs: 'Affordable evening and late-night group meals',
      value_proposition: 'Value combos with referral rewards',
      primary_channel: 'social_media',
    },
  ]);

  // Break-Even
  const [fixedCosts, setFixedCosts] = useState('120000');
  const [variableCost, setVariableCost] = useState('195');
  const [pricePerOrder, setPricePerOrder] = useState('320');
  const [assumptions, setAssumptions] = useState('Monthly fixed operations and core tech overhead.');

  const listQuery = useQuery({
    queryKey: ['frameworks', sessionId],
    queryFn: () => frameworkApi.list(sessionId!),
    enabled: Boolean(sessionId),
  });

  function buildContentJson(): Record<string, unknown> {
    if (activeTab === 'swot') {
      return {
        strengths: strengths.split('\n').map((s) => s.trim()).filter(Boolean),
        weaknesses: weaknesses.split('\n').map((s) => s.trim()).filter(Boolean),
        opportunities: opportunities.split('\n').map((s) => s.trim()).filter(Boolean),
        threats: threats.split('\n').map((s) => s.trim()).filter(Boolean),
      };
    }
    if (activeTab === 'customer_segmentation') {
      return { segments };
    }
    return {
      fixed_costs_inr: fixedCosts,
      variable_cost_per_order_inr: variableCost,
      price_per_order_inr: pricePerOrder,
      assumptions,
    };
  }

  const saveMutation = useMutation({
    mutationFn: () => {
      const content_json = buildContentJson();
      if (editingId) {
        return frameworkApi.update(editingId, {
          title: title.trim(),
          content_json,
          summary_notes: summaryNotes.trim(),
        });
      }
      return frameworkApi.create(sessionId!, {
        framework_type: activeTab,
        title: title.trim(),
        content_json,
        summary_notes: summaryNotes.trim(),
      });
    },
    onSuccess: async (saved) => {
      setSavedNotice(
        editingId
          ? `Updated "${saved.title}" to Revision ${saved.revision_number} (prior version archived).`
          : `Saved "${saved.title}" (${formatLabel(saved.framework_type)}) to PostgreSQL.`,
      );
      setEditingId(null);
      setSummaryNotes('');
      await queryClient.invalidateQueries({ queryKey: ['frameworks', sessionId] });
    },
  });

  const evaluateMutation = useMutation({
    mutationFn: (analysis: FrameworkAnalysis) =>
      aiApi.evaluate(sessionId!, {
        evaluation_scope: 'mission',
        learner_submission: `Framework (${analysis.framework_type}): ${analysis.title}. Summary: ${analysis.summary_notes}. Metrics: ${JSON.stringify(
          analysis.calculated_metrics_json,
        )}`,
      }),
    onSuccess: async (res) => {
      setEvalResult(res);
      await queryClient.invalidateQueries({ queryKey: ['ai-evaluations', sessionId] });
    },
  });

  function startEditing(item: FrameworkAnalysis) {
    setEditingId(item.id);
    setActiveTab(item.framework_type);
    setTitle(item.title);
    setSummaryNotes(item.summary_notes);
    if (item.framework_type === 'swot') {
      const c = item.content_json as Record<string, string[]>;
      setStrengths((c.strengths ?? []).join('\n'));
      setWeaknesses((c.weaknesses ?? []).join('\n'));
      setOpportunities((c.opportunities ?? []).join('\n'));
      setThreats((c.threats ?? []).join('\n'));
    } else if (item.framework_type === 'customer_segmentation') {
      const c = item.content_json as { segments?: typeof segments };
      if (Array.isArray(c.segments) && c.segments.length > 0) setSegments(c.segments);
    } else if (item.framework_type === 'break_even') {
      const c = item.content_json as Record<string, string>;
      if (c.fixed_costs_inr) setFixedCosts(String(c.fixed_costs_inr));
      if (c.variable_cost_per_order_inr) setVariableCost(String(c.variable_cost_per_order_inr));
      if (c.price_per_order_inr) setPricePerOrder(String(c.price_per_order_inr));
      if (c.assumptions) setAssumptions(String(c.assumptions));
    }
    setSavedNotice(`Editing "${item.title}" (Rev ${item.revision_number}). Saving will archive the previous revision.`);
  }

  if (listQuery.isLoading) {
    return <LoadingBlock label="Loading Theory-to-Reality Framework Workspace..." />;
  }

  const savedAnalyses = listQuery.data ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="border-b border-[#C9E4DE] pb-5">
        <Badge variant="indigo">
          <Layers className="h-3.5 w-3.5" />
          <span>Theory to Reality · Business Framework Workspace</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">Apply Management Frameworks to QuickBite</h1>
        <p className="mt-1 text-sm text-[#6F8582]">
          Create, edit (with full revision history), and persist SWOT, Customer Segmentation, and Decimal Break-Even analyses to PostgreSQL.
        </p>
      </div>

      <AICharacterCard
        agent="learning_evaluator"
        status={evaluateMutation.isPending ? 'thinking' : evaluateMutation.error ? 'error' : 'ready'}
        compact
        message="Save your structured framework analysis below, then click 'Evaluate with Gemini AI' for 5-criterion rubric feedback."
      />

      <div className="flex flex-wrap gap-2">
        {(
          [
            { id: 'swot', label: 'SWOT Analysis' },
            { id: 'customer_segmentation', label: 'Customer Segmentation' },
            { id: 'break_even', label: 'Break-Even Thinking' },
          ] as const
        ).map((tab) => (
          <button
            key={tab.id}
            type="button"
            disabled={Boolean(editingId) && activeTab !== tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`rounded-xl px-4 py-2 text-xs font-semibold transition-all disabled:opacity-40 ${
              activeTab === tab.id
                ? 'bg-[#087F80] text-[#073B3A] font-bold'
                : 'border border-[#C9E4DE] bg-[#FFFFFF] text-[#6F8582] hover:text-[#172C2B]'
            }`}
          >
            {tab.label}
          </button>
        ))}
        {editingId ? (
          <button
            type="button"
            onClick={() => setEditingId(null)}
            className="rounded-xl px-3 py-2 text-xs font-semibold text-[#087F80] hover:underline"
          >
            Cancel Edit
          </button>
        ) : null}
      </div>

      {savedNotice ? <SuccessBanner message={savedNotice} /> : null}
      {saveMutation.error ? <ErrorBanner error={saveMutation.error} /> : null}
      {evaluateMutation.error ? <ErrorBanner error={evaluateMutation.error} title="Learning Evaluator unavailable" /> : null}

      <GlassPanel elevated className="p-6">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setSavedNotice(null);
            saveMutation.mutate();
          }}
          className="space-y-4"
        >
          <div>
            <label htmlFor="fw-title" className="block text-xs font-semibold uppercase text-[#6F8582]">
              Analysis Title
            </label>
            <input
              id="fw-title"
              type="text"
              required
              minLength={3}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
            />
          </div>

          {activeTab === 'swot' ? (
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="swot-s" className="block text-xs font-semibold text-[#087F80]">
                  Strengths (one per line)
                </label>
                <textarea id="swot-s" rows={3} required value={strengths} onChange={(e) => setStrengths(e.target.value)} className="mt-1 w-full rounded-xl border px-3 py-2 text-sm" />
              </div>
              <div>
                <label htmlFor="swot-w" className="block text-xs font-semibold text-[#087F80]">
                  Weaknesses (one per line)
                </label>
                <textarea id="swot-w" rows={3} required value={weaknesses} onChange={(e) => setWeaknesses(e.target.value)} className="mt-1 w-full rounded-xl border px-3 py-2 text-sm" />
              </div>
              <div>
                <label htmlFor="swot-o" className="block text-xs font-semibold text-[#087F80]">
                  Opportunities (one per line)
                </label>
                <textarea id="swot-o" rows={3} required value={opportunities} onChange={(e) => setOpportunities(e.target.value)} className="mt-1 w-full rounded-xl border px-3 py-2 text-sm" />
              </div>
              <div>
                <label htmlFor="swot-t" className="block text-xs font-semibold text-[#F43F5E]">
                  Threats (one per line)
                </label>
                <textarea id="swot-t" rows={3} required value={threats} onChange={(e) => setThreats(e.target.value)} className="mt-1 w-full rounded-xl border px-3 py-2 text-sm" />
              </div>
            </div>
          ) : null}

          {activeTab === 'customer_segmentation' ? (
            <div className="space-y-3">
              {segments.map((seg, idx) => (
                <div key={idx} className="grid gap-3 rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-4 sm:grid-cols-2">
                  <input type="text" required value={seg.name} onChange={(e) => setSegments((prev) => prev.map((s, i) => (i === idx ? { ...s, name: e.target.value } : s)))} placeholder="Segment name" className="rounded-xl border px-3 py-1.5 text-sm" />
                  <input type="text" value={seg.primary_channel} onChange={(e) => setSegments((prev) => prev.map((s, i) => (i === idx ? { ...s, primary_channel: e.target.value } : s)))} placeholder="Primary channel" className="rounded-xl border px-3 py-1.5 text-sm" />
                  <input type="text" required value={seg.needs} onChange={(e) => setSegments((prev) => prev.map((s, i) => (i === idx ? { ...s, needs: e.target.value } : s)))} placeholder="Core customer needs" className="rounded-xl border px-3 py-1.5 text-sm" />
                  <input type="text" required value={seg.value_proposition} onChange={(e) => setSegments((prev) => prev.map((s, i) => (i === idx ? { ...s, value_proposition: e.target.value } : s)))} placeholder="QuickBite value proposition" className="rounded-xl border px-3 py-1.5 text-sm" />
                </div>
              ))}
              <GlowButton
                type="button"
                variant="ghost"
                onClick={() => setSegments((prev) => [...prev, { name: '', needs: '', value_proposition: '', primary_channel: '' }])}
                className="px-3 py-1.5 text-xs"
              >
                <Plus className="h-3.5 w-3.5" />
                <span>Add Segment</span>
              </GlowButton>
            </div>
          ) : null}

          {activeTab === 'break_even' ? (
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label htmlFor="be-fixed" className="block text-xs font-semibold text-[#6F8582]">Fixed Costs (INR)</label>
                  <input id="be-fixed" type="number" min={0} required value={fixedCosts} onChange={(e) => setFixedCosts(e.target.value)} className="mt-1 w-full rounded-xl border px-3 py-2 text-sm tabular-nums" />
                </div>
                <div>
                  <label htmlFor="be-var" className="block text-xs font-semibold text-[#6F8582]">Variable Cost / Order (INR)</label>
                  <input id="be-var" type="number" min={0} required value={variableCost} onChange={(e) => setVariableCost(e.target.value)} className="mt-1 w-full rounded-xl border px-3 py-2 text-sm tabular-nums" />
                </div>
                <div>
                  <label htmlFor="be-price" className="block text-xs font-semibold text-[#6F8582]">Price / Order (INR)</label>
                  <input id="be-price" type="number" min={1} required value={pricePerOrder} onChange={(e) => setPricePerOrder(e.target.value)} className="mt-1 w-full rounded-xl border px-3 py-2 text-sm tabular-nums" />
                </div>
              </div>
              <div>
                <label htmlFor="be-assump" className="block text-xs font-semibold text-[#6F8582]">Cost &amp; Volume Assumptions</label>
                <input id="be-assump" type="text" value={assumptions} onChange={(e) => setAssumptions(e.target.value)} className="mt-1 w-full rounded-xl border px-3 py-2 text-sm" />
              </div>
              <p className="flex items-center gap-1.5 text-xs text-[#087F80]">
                <Calculator className="h-3.5 w-3.5" />
                <span>Break-even orders, revenue, and contribution margin are computed deterministically on the backend using Decimal math.</span>
              </p>
            </div>
          ) : null}

          <div>
            <label htmlFor="fw-summary" className="block text-xs font-semibold uppercase text-[#6F8582]">
              Strategic Synthesis &amp; Actionable Takeaway (min 10 chars)
            </label>
            <textarea
              id="fw-summary"
              required
              minLength={10}
              rows={3}
              value={summaryNotes}
              onChange={(e) => setSummaryNotes(e.target.value)}
              placeholder="Explain how this framework informs your next QuickBite operating decision..."
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
            />
          </div>

          <GlowButton type="submit" disabled={saveMutation.isPending}>
            <Save className="h-4 w-4" />
            <span>
              {saveMutation.isPending
                ? 'Saving...'
                : editingId
                  ? 'Save Updated Revision'
                  : 'Save Framework Analysis'}
            </span>
          </GlowButton>
        </form>
      </GlassPanel>

      {evalResult ? (
        <GlassPanel elevated className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Badge variant="indigo">Learning Evaluator Feedback · Score {evalResult.evaluation.score}/100</Badge>
            <Badge variant={evalResult.evaluation.mastery_level === 'mastery' ? 'emerald' : 'teal'}>
              {formatLabel(evalResult.evaluation.mastery_level)}
            </Badge>
          </div>
          <p className="mt-2 text-sm text-[#172C2B]">{evalResult.evaluation.rubric_breakdown.score_reasoning}</p>
        </GlassPanel>
      ) : null}

      <GlassPanel className="p-6">
        <h2 className="text-lg font-semibold text-[#172C2B]">Saved Framework Analyses ({savedAnalyses.length})</h2>
        <div className="mt-4 space-y-3">
          {savedAnalyses.length === 0 ? (
            <p className="text-sm text-[#6F8582]">No framework analyses saved yet in this session.</p>
          ) : (
            savedAnalyses.map((item) => (
              <div key={item.id} className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-[#172C2B]">{item.title}</span>
                    <Badge variant="indigo">{formatLabel(item.framework_type)}</Badge>
                    <Badge variant="slate">Rev {item.revision_number}</Badge>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <GlowButton
                      type="button"
                      variant="ghost"
                      onClick={() => startEditing(item)}
                      className="px-3 py-1.5 text-xs"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                      <span>Edit</span>
                    </GlowButton>
                    <GlowButton
                      type="button"
                      variant="secondary"
                      disabled={evaluateMutation.isPending}
                      onClick={() => evaluateMutation.mutate(item)}
                      className="px-3 py-1.5 text-xs"
                    >
                      <Sparkles className="h-3.5 w-3.5" />
                      <span>{evaluateMutation.isPending ? 'Evaluating...' : 'Evaluate with Gemini AI'}</span>
                    </GlowButton>
                  </div>
                </div>
                <p className="mt-2 text-sm text-[#6F8582]">{item.summary_notes}</p>
                {item.framework_type === 'break_even' ? (
                  <div className="mt-3 flex flex-wrap gap-2 text-xs">
                    <Badge variant="emerald">
                      Break-Even Orders: {String(item.calculated_metrics_json.break_even_orders)}
                    </Badge>
                    <Badge variant="teal">
                      Revenue: {formatINR(String(item.calculated_metrics_json.break_even_revenue_inr))}
                    </Badge>
                    <Badge variant="slate">
                      Margin: {formatINR(String(item.calculated_metrics_json.contribution_margin_per_order_inr))}/order
                    </Badge>
                  </div>
                ) : null}
                <p className="mt-2 text-[11px] text-[#6F8582]">Saved {formatDateTime(item.updated_at)}</p>
              </div>
            ))
          )}
        </div>
      </GlassPanel>
    </div>
  );
}
