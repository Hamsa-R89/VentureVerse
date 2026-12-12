import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Calculator, Layers, Plus, Save, Sparkles } from 'lucide-react';
import { aiApi, frameworkApi } from '../api/services';
import {
  Badge,
  Card,
  ErrorBanner,
  LoadingBlock,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatDateTime, formatINR, formatLabel } from '../lib/format';
import type { FrameworkAnalysis, FrameworkType, LearningEvaluationSubmissionResponse } from '../types/api';

export function FrameworkWorkspacePage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<FrameworkType>('swot');
  const [title, setTitle] = useState('QuickBite Bengaluru Framework Analysis');
  const [summaryNotes, setSummaryNotes] = useState('');
  const [savedNotice, setSavedNotice] = useState<string | null>(null);
  const [evalResult, setEvalResult] = useState<LearningEvaluationSubmissionResponse | null>(null);

  // SWOT fields
  const [strengths, setStrengths] = useState('Hyperlocal Bengaluru delivery speed\nStrong tech-enabled order tracking');
  const [weaknesses, setWeaknesses] = useState('Limited initial 350 orders/turn delivery capacity');
  const [opportunities, setOpportunities] = useState('Growing demand from Bengaluru working professionals');
  const [threats, setThreats] = useState('Discount wars from larger food delivery incumbents');

  // Customer Segmentation fields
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

  // Break-Even fields
  const [fixedCosts, setFixedCosts] = useState('120000');
  const [variableCost, setVariableCost] = useState('195');
  const [pricePerOrder, setPricePerOrder] = useState('320');
  const [assumptions, setAssumptions] = useState('Monthly fixed operations and core tech overhead.');

  const listQuery = useQuery({
    queryKey: ['frameworks', sessionId],
    queryFn: () => frameworkApi.list(sessionId!),
    enabled: Boolean(sessionId),
  });

  const saveMutation = useMutation({
    mutationFn: () => {
      let content_json: Record<string, unknown>;
      if (activeTab === 'swot') {
        content_json = {
          strengths: strengths.split('\n').map((s) => s.trim()).filter(Boolean),
          weaknesses: weaknesses.split('\n').map((s) => s.trim()).filter(Boolean),
          opportunities: opportunities.split('\n').map((s) => s.trim()).filter(Boolean),
          threats: threats.split('\n').map((s) => s.trim()).filter(Boolean),
        };
      } else if (activeTab === 'customer_segmentation') {
        content_json = { segments };
      } else {
        content_json = {
          fixed_costs_inr: fixedCosts,
          variable_cost_per_order_inr: variableCost,
          price_per_order_inr: pricePerOrder,
          assumptions,
        };
      }
      return frameworkApi.create(sessionId!, {
        framework_type: activeTab,
        title: title.trim(),
        content_json,
        summary_notes: summaryNotes.trim(),
      });
    },
    onSuccess: async (saved) => {
      setSavedNotice(`Saved "${saved.title}" (${formatLabel(saved.framework_type)}) to PostgreSQL.`);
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

  if (listQuery.isLoading) {
    return <LoadingBlock label="Loading Theory-to-Reality Framework Workspace..." />;
  }

  const savedAnalyses = listQuery.data ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="border-b border-slate-200 pb-5">
        <Badge variant="indigo">
          <Layers className="h-3.5 w-3.5" />
          <span>Theory to Reality · Business Framework Workspace</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-slate-900">Apply Management Frameworks to QuickBite</h1>
        <p className="mt-1 text-sm text-slate-600">
          Build and persist SWOT, Customer Segmentation, and Break-Even analyses directly to PostgreSQL, then submit them for live Gemini Learning Evaluator feedback.
        </p>
      </div>

      {/* Framework Tabs */}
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
            onClick={() => setActiveTab(tab.id)}
            className={`rounded-lg px-4 py-2 text-xs font-semibold transition-colors ${
              activeTab === tab.id
                ? 'bg-indigo-600 text-white'
                : 'bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {savedNotice ? <SuccessBanner message={savedNotice} /> : null}
      {saveMutation.error ? <ErrorBanner error={saveMutation.error} /> : null}
      {evaluateMutation.error ? <ErrorBanner error={evaluateMutation.error} title="Learning Evaluator unavailable" /> : null}

      <Card className="p-6">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setSavedNotice(null);
            saveMutation.mutate();
          }}
          className="space-y-4"
        >
          <div>
            <label htmlFor="fw-title" className="block text-xs font-semibold uppercase text-slate-600">
              Analysis Title
            </label>
            <input
              id="fw-title"
              type="text"
              required
              minLength={3}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          {activeTab === 'swot' ? (
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="swot-s" className="block text-xs font-semibold text-emerald-700">
                  Strengths (one per line)
                </label>
                <textarea
                  id="swot-s"
                  rows={3}
                  required
                  value={strengths}
                  onChange={(e) => setStrengths(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label htmlFor="swot-w" className="block text-xs font-semibold text-amber-700">
                  Weaknesses (one per line)
                </label>
                <textarea
                  id="swot-w"
                  rows={3}
                  required
                  value={weaknesses}
                  onChange={(e) => setWeaknesses(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label htmlFor="swot-o" className="block text-xs font-semibold text-indigo-700">
                  Opportunities (one per line)
                </label>
                <textarea
                  id="swot-o"
                  rows={3}
                  required
                  value={opportunities}
                  onChange={(e) => setOpportunities(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label htmlFor="swot-t" className="block text-xs font-semibold text-rose-700">
                  Threats (one per line)
                </label>
                <textarea
                  id="swot-t"
                  rows={3}
                  required
                  value={threats}
                  onChange={(e) => setThreats(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>
          ) : null}

          {activeTab === 'customer_segmentation' ? (
            <div className="space-y-3">
              {segments.map((seg, idx) => (
                <div key={idx} className="grid gap-3 rounded-xl border border-slate-200 p-4 sm:grid-cols-2">
                  <input
                    type="text"
                    required
                    value={seg.name}
                    onChange={(e) =>
                      setSegments((prev) =>
                        prev.map((s, i) => (i === idx ? { ...s, name: e.target.value } : s)),
                      )
                    }
                    placeholder="Segment name"
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                  />
                  <input
                    type="text"
                    value={seg.primary_channel}
                    onChange={(e) =>
                      setSegments((prev) =>
                        prev.map((s, i) => (i === idx ? { ...s, primary_channel: e.target.value } : s)),
                      )
                    }
                    placeholder="Primary channel"
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                  />
                  <input
                    type="text"
                    required
                    value={seg.needs}
                    onChange={(e) =>
                      setSegments((prev) =>
                        prev.map((s, i) => (i === idx ? { ...s, needs: e.target.value } : s)),
                      )
                    }
                    placeholder="Core customer needs"
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                  />
                  <input
                    type="text"
                    required
                    value={seg.value_proposition}
                    onChange={(e) =>
                      setSegments((prev) =>
                        prev.map((s, i) => (i === idx ? { ...s, value_proposition: e.target.value } : s)),
                      )
                    }
                    placeholder="QuickBite value proposition"
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                  />
                </div>
              ))}
              <button
                type="button"
                onClick={() =>
                  setSegments((prev) => [
                    ...prev,
                    { name: '', needs: '', value_proposition: '', primary_channel: '' },
                  ])
                }
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                <Plus className="h-3.5 w-3.5" />
                <span>Add Segment</span>
              </button>
            </div>
          ) : null}

          {activeTab === 'break_even' ? (
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label htmlFor="be-fixed" className="block text-xs font-semibold text-slate-700">
                    Fixed Costs (INR)
                  </label>
                  <input
                    id="be-fixed"
                    type="number"
                    min={0}
                    required
                    value={fixedCosts}
                    onChange={(e) => setFixedCosts(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums"
                  />
                </div>
                <div>
                  <label htmlFor="be-var" className="block text-xs font-semibold text-slate-700">
                    Variable Cost / Order (INR)
                  </label>
                  <input
                    id="be-var"
                    type="number"
                    min={0}
                    required
                    value={variableCost}
                    onChange={(e) => setVariableCost(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums"
                  />
                </div>
                <div>
                  <label htmlFor="be-price" className="block text-xs font-semibold text-slate-700">
                    Price / Order (INR)
                  </label>
                  <input
                    id="be-price"
                    type="number"
                    min={1}
                    required
                    value={pricePerOrder}
                    onChange={(e) => setPricePerOrder(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tabular-nums"
                  />
                </div>
              </div>
              <div>
                <label htmlFor="be-assump" className="block text-xs font-semibold text-slate-700">
                  Cost & Volume Assumptions
                </label>
                <input
                  id="be-assump"
                  type="text"
                  value={assumptions}
                  onChange={(e) => setAssumptions(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <p className="flex items-center gap-1.5 text-xs text-slate-500">
                <Calculator className="h-3.5 w-3.5 text-indigo-600" />
                <span>Break-even orders, revenue, and contribution margin are computed deterministically on the backend using Decimal math.</span>
              </p>
            </div>
          ) : null}

          <div>
            <label htmlFor="fw-summary" className="block text-xs font-semibold uppercase text-slate-600">
              Strategic Synthesis & Actionable Takeaway (minimum 10 characters)
            </label>
            <textarea
              id="fw-summary"
              required
              minLength={10}
              rows={3}
              value={summaryNotes}
              onChange={(e) => setSummaryNotes(e.target.value)}
              placeholder="Explain how this framework informs your next QuickBite operating decision..."
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={saveMutation.isPending}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Save className="h-4 w-4" />
            <span>{saveMutation.isPending ? 'Saving...' : 'Save Framework Analysis'}</span>
          </button>
        </form>
      </Card>

      {evalResult ? (
        <Card className="border-indigo-200 bg-indigo-50/40 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Badge variant="indigo">Learning Evaluator Feedback · Score {evalResult.evaluation.score}/100</Badge>
            <Badge variant={evalResult.evaluation.mastery_level === 'mastery' ? 'emerald' : 'slate'}>
              {formatLabel(evalResult.evaluation.mastery_level)}
            </Badge>
          </div>
          <p className="mt-2 text-sm text-slate-800">{evalResult.evaluation.rubric_breakdown.score_reasoning}</p>
        </Card>
      ) : null}

      {/* Persisted Framework Analyses */}
      <Card className="p-6">
        <h2 className="text-lg font-semibold text-slate-900">Saved Framework Analyses ({savedAnalyses.length})</h2>
        <div className="mt-4 space-y-3">
          {savedAnalyses.length === 0 ? (
            <p className="text-sm text-slate-500">No framework analyses saved yet in this session.</p>
          ) : (
            savedAnalyses.map((item) => (
              <div key={item.id} className="rounded-xl border border-slate-200 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-900">{item.title}</span>
                    <Badge variant="indigo">{formatLabel(item.framework_type)}</Badge>
                    <Badge variant="slate">Rev {item.revision_number}</Badge>
                  </div>
                  <button
                    type="button"
                    disabled={evaluateMutation.isPending}
                    onClick={() => evaluateMutation.mutate(item)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 disabled:opacity-50"
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    <span>{evaluateMutation.isPending ? 'Evaluating...' : 'Evaluate with Gemini AI'}</span>
                  </button>
                </div>
                <p className="mt-2 text-sm text-slate-700">{item.summary_notes}</p>
                {item.framework_type === 'break_even' ? (
                  <div className="mt-3 flex flex-wrap gap-3 text-xs">
                    <span className="rounded-lg bg-emerald-50 px-3 py-1 font-semibold text-emerald-800">
                      Break-Even Orders: {String(item.calculated_metrics_json.break_even_orders)}
                    </span>
                    <span className="rounded-lg bg-slate-100 px-3 py-1 font-semibold text-slate-800">
                      Break-Even Revenue: {formatINR(String(item.calculated_metrics_json.break_even_revenue_inr))}
                    </span>
                    <span className="rounded-lg bg-slate-100 px-3 py-1 font-medium text-slate-700">
                      Contribution Margin: {formatINR(String(item.calculated_metrics_json.contribution_margin_per_order_inr))}/order
                    </span>
                  </div>
                ) : null}
                <p className="mt-2 text-[11px] text-slate-400">Saved {formatDateTime(item.updated_at)}</p>
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
}
