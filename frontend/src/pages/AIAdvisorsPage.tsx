import React, { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { BrainCircuit, Send, Sparkles } from 'lucide-react';
import { advisorApi, type AdvisorRole } from '../api/startups';
import {
  Badge,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  InfoCallout,
  LoadingBlock,
} from '../components/ui/Primitives';
import { formatDateTime } from '../lib/format';

const ADVISORS: Array<{ role: AdvisorRole; title: string; focus: string }> = [
  { role: 'strategy', title: 'Strategy Advisor', focus: 'Positioning, market opportunities & competition' },
  { role: 'finance', title: 'Finance Advisor', focus: 'Cash flow, unit economics, runway & profitability' },
  { role: 'marketing', title: 'Marketing Advisor', focus: 'Segmentation, acquisition channels, CAC & ROI' },
  { role: 'operations', title: 'Operations Advisor', focus: 'Capacity planning, fulfilment & bottlenecks' },
  { role: 'hr', title: 'HR Advisor', focus: 'Workforce capacity, hiring & team morale' },
  { role: 'technology', title: 'Technology Advisor', focus: 'Infrastructure, scalability & efficiency' },
];

export function AIAdvisorsPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();
  const [role, setRole] = useState<AdvisorRole>('strategy');
  const [question, setQuestion] = useState('');

  const historyQuery = useQuery({
    queryKey: ['advisor-recommendations', sessionId],
    queryFn: () => advisorApi.list(sessionId!),
    enabled: Boolean(sessionId),
  });

  const consultMutation = useMutation({
    mutationFn: () => advisorApi.consult(sessionId!, { advisor_role: role, question: question.trim() }),
    onSuccess: async () => {
      setQuestion('');
      await queryClient.invalidateQueries({ queryKey: ['advisor-recommendations', sessionId] });
    },
  });

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (question.trim().length < 5) return;
    consultMutation.mutate();
  }

  const recommendations = historyQuery.data ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="border-b border-white/10 pb-5">
        <Badge variant="indigo">
          <BrainCircuit className="h-3.5 w-3.5" />
          <span>6 Specialist AI Business Advisors</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#F5F7FF]">Executive AI Advisory Board</h1>
        <p className="mt-1 text-sm text-[#9BA9C2]">
          Consult Strategy, Finance, Marketing, Operations, HR, and Technology advisors grounded strictly in your
          startup&apos;s persisted PostgreSQL metrics. Advisors never bypass backend validation or auto-mutate state.
        </p>
      </div>

      <InfoCallout title="Strict Grounding Guarantee">
        Every advisor separates <strong>Cited Actual Persisted Metrics</strong> from{' '}
        <strong>Labeled Assumptions</strong> and <strong>Missing Information</strong>. You decide which actions to
        execute in Decision Arena or Marketing Arena.
      </InfoCallout>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {ADVISORS.map((adv) => (
          <button
            key={adv.role}
            type="button"
            onClick={() => setRole(adv.role)}
            className={`rounded-xl border p-4 text-left transition-all ${
              role === adv.role
                ? 'border-[#8B7CFF] bg-[#8B7CFF]/15 ring-1 ring-[#37D6C0]'
                : 'border-white/10 bg-[#111A2E]/70 hover:bg-white/5'
            }`}
          >
            <p className="text-sm font-bold text-[#F5F7FF]">{adv.title}</p>
            <p className="mt-1 text-xs text-[#9BA9C2]">{adv.focus}</p>
          </button>
        ))}
      </div>

      {consultMutation.error ? <ErrorBanner error={consultMutation.error} /> : null}

      <GlassPanel elevated className="p-5">
        <form onSubmit={handleSubmit} className="space-y-3">
          <label className="block text-xs font-semibold text-[#C5D1E8]">
            Ask your {ADVISORS.find((a) => a.role === role)?.title}
          </label>
          <textarea
            rows={3}
            required
            minLength={5}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g., Given our current cash balance and capacity utilization, what is our biggest financial risk next turn?"
            className="w-full rounded-xl border border-white/15 bg-[#0B1020] px-3.5 py-2.5 text-sm text-[#F5F7FF]"
          />
          <div className="flex justify-end">
            <GlowButton type="submit" disabled={consultMutation.isPending}>
              <Send className="h-4 w-4" />
              <span>{consultMutation.isPending ? 'Consulting Gemini Advisor...' : 'Request Grounded Advice'}</span>
            </GlowButton>
          </div>
        </form>
      </GlassPanel>

      <div className="space-y-4">
        <h2 className="text-base font-bold text-[#F5F7FF]">Persisted Advisory History ({recommendations.length})</h2>
        {historyQuery.isLoading ? (
          <LoadingBlock label="Loading persisted advisory records..." />
        ) : recommendations.length === 0 ? (
          <GlassPanel className="p-6 text-center text-sm text-[#9BA9C2]">
            No specialist advisor consultations yet for this session.
          </GlassPanel>
        ) : (
          recommendations.map((rec) => (
            <GlassPanel key={rec.id} className="space-y-3 p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge variant="teal">
                    <Sparkles className="h-3 w-3" />
                    <span>{rec.advisor_role.toUpperCase()} ADVISOR</span>
                  </Badge>
                  <span className="text-xs text-[#9BA9C2]">Turn {rec.turn_number}</span>
                </div>
                <span className="text-xs text-[#9BA9C2]">{formatDateTime(rec.created_at)}</span>
              </div>
              <p className="text-sm text-[#F5F7FF]">{rec.summary}</p>
              <div className="grid gap-3 md:grid-cols-3">
                <div className="rounded-lg border border-white/10 bg-[#0B1020]/60 p-3 text-xs">
                  <p className="font-semibold text-[#39D9A5]">Recommendations</p>
                  <ul className="mt-1 space-y-1 text-[#D6E0F5]">
                    {rec.recommendations_json.map((r) => (
                      <li key={r}>• {r}</li>
                    ))}
                  </ul>
                </div>
                <div className="rounded-lg border border-white/10 bg-[#0B1020]/60 p-3 text-xs">
                  <p className="font-semibold text-[#37D6C0]">Cited Persisted Metrics</p>
                  <ul className="mt-1 space-y-1 text-[#D6E0F5]">
                    {Object.entries(rec.cited_metrics_json).map(([k, v]) => (
                      <li key={k}>
                        <strong>{k}:</strong> {v}
                      </li>
                    ))}
                  </ul>
                </div>
                <div className="rounded-lg border border-white/10 bg-[#0B1020]/60 p-3 text-xs">
                  <p className="font-semibold text-[#F6B94B]">Assumptions &amp; Missing Info</p>
                  <ul className="mt-1 space-y-1 text-[#D6E0F5]">
                    {[...rec.assumptions_json, ...rec.missing_info_json].map((a) => (
                      <li key={a}>• {a}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </GlassPanel>
          ))
        )}
      </div>
    </div>
  );
}
