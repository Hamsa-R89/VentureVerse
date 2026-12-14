import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  CheckCircle2,
  MessageSquare,
  PlusCircle,
  Send,
  Sparkles,
  Zap,
} from 'lucide-react';
import {
  companyApi,
  type CompanyScenarioEvent,
  type CompanyState,
  type ResolveScenarioResponse,
} from '../../api/company';
import { Badge, ErrorBanner, GlowButton, LoadingBlock } from '../ui/Primitives';

interface Props {
  company: CompanyState;
}

function aiSourceLabel(source: string): { label: string; variant: 'teal' | 'amber' | 'indigo' | 'rose' } {
  if (source === 'gemini') return { label: 'Live Gemini AI', variant: 'teal' };
  if (source === 'deterministic_fallback') return { label: 'Deterministic Fallback', variant: 'amber' };
  if (source === 'user') return { label: 'Founder', variant: 'indigo' };
  return { label: 'Simulation Engine', variant: 'indigo' };
}

function severityVariant(sev: string): 'rose' | 'amber' | 'teal' | 'indigo' {
  if (sev === 'critical') return 'rose';
  if (sev === 'high') return 'amber';
  if (sev === 'medium') return 'indigo';
  return 'teal';
}

export function LiveScenariosPanel({ company }: Props) {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [focusFilter, setFocusFilter] = useState<'auto' | 'customer' | 'investor' | 'marketing' | 'finance'>('auto');
  const [discussInput, setDiscussInput] = useState('');
  const [customPlan, setCustomPlan] = useState('');
  const [lastReasoningNote, setLastReasoningNote] = useState<string | null>(null);
  const [lastResolution, setLastResolution] = useState<ResolveScenarioResponse | null>(null);

  const scenariosQuery = useQuery({
    queryKey: ['company-scenarios', company.session_id],
    queryFn: () => companyApi.listScenarios(company.session_id),
  });

  const events = scenariosQuery.data ?? [];
  const activeEvent: CompanyScenarioEvent | null =
    events.find((e) => e.id === selectedId) ??
    events.find((e) => e.status !== 'resolved') ??
    events[0] ??
    null;

  const invalidateAll = async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ['company-scenarios', company.session_id] }),
      queryClient.invalidateQueries({ queryKey: ['company-state'] }),
      queryClient.invalidateQueries({ queryKey: ['game-world-state'] }),
      queryClient.invalidateQueries({ queryKey: ['learner-progress'] }),
    ]);
  };

  const generateMutation = useMutation({
    mutationFn: () => {
      const payload: {
        session_id: string;
        stakeholder_type?: string;
        department?: string;
      } = { session_id: company.session_id };
      if (focusFilter === 'customer') payload.stakeholder_type = 'customer';
      else if (focusFilter === 'investor') payload.stakeholder_type = 'investor';
      else if (focusFilter === 'marketing') payload.department = 'Marketing';
      else if (focusFilter === 'finance') payload.department = 'Finance';
      return companyApi.generateScenario(payload);
    },
    onSuccess: async (created) => {
      setSelectedId(created.id);
      setLastReasoningNote(null);
      setLastResolution(null);
      await invalidateAll();
    },
  });

  const discussMutation = useMutation({
    mutationFn: (payload: { eventId: string; message: string }) =>
      companyApi.discussScenario(payload.eventId, { message: payload.message }),
    onSuccess: async (res) => {
      setDiscussInput('');
      setLastReasoningNote(res.reasoning_feedback);
      await invalidateAll();
    },
  });

  const resolveMutation = useMutation({
    mutationFn: (payload: { eventId: string; option_key?: string; custom_response?: string }) =>
      companyApi.resolveScenario(payload.eventId, {
        option_key: payload.option_key ?? null,
        custom_response: payload.custom_response ?? null,
      }),
    onSuccess: async (res) => {
      setCustomPlan('');
      setLastResolution(res);
      await invalidateAll();
    },
  });

  const escalateMutation = useMutation({
    mutationFn: () => companyApi.escalateScenarios(company.session_id),
    onSuccess: async () => {
      await invalidateAll();
    },
  });

  if (scenariosQuery.isLoading) {
    return <LoadingBlock label="Loading live company situations..." />;
  }

  return (
    <div className="space-y-3 text-xs">
      {/* Header & Dynamic Generator Controls */}
      <div className="rounded-2xl border border-[#37D6C0]/30 bg-[#37D6C0]/10 p-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="font-bold text-[#F5F7FF]">Live Company Situations &amp; Stakeholder Conversations</p>
            <p className="text-[11px] text-[#CBD5E1]">
              Dynamic {company.industry_code.toUpperCase()} problems, customer issues &amp; investor questions tied to real PostgreSQL state.
            </p>
            <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
              <Badge variant="amber">
                Open: {events.filter((e) => e.status === 'open' || e.status === 'in_discussion').length}
              </Badge>
              <Badge variant="teal">
                Resolved: {events.filter((e) => e.status === 'resolved').length}
              </Badge>
              {events.some((e) => e.status === 'escalated') ? (
                <Badge variant="rose">
                  Escalated: {events.filter((e) => e.status === 'escalated').length}
                </Badge>
              ) : null}
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            <select
              aria-label="Scenario Focus"
              value={focusFilter}
              onChange={(e) => setFocusFilter(e.target.value as typeof focusFilter)}
              className="rounded-xl border border-white/15 bg-[#0B1020] px-2 py-1.5 text-[11px] text-[#F5F7FF]"
            >
              <option value="auto">Auto (State-Driven)</option>
              <option value="customer">Customer Issue</option>
              <option value="investor">Investor / Boardroom</option>
              <option value="marketing">Marketing Problem</option>
              <option value="finance">Finance / Runway</option>
            </select>
            <GlowButton
              variant="primary"
              className="px-2.5 py-1.5 text-[11px]"
              disabled={generateMutation.isPending}
              onClick={() => generateMutation.mutate()}
            >
              <PlusCircle className="h-3.5 w-3.5" />
              <span>{generateMutation.isPending ? 'Generating...' : 'New Situation'}</span>
            </GlowButton>
            <button
              type="button"
              disabled={escalateMutation.isPending}
              onClick={() => escalateMutation.mutate()}
              className="inline-flex items-center gap-1 rounded-xl border border-[#F6C453]/35 bg-[#F6C453]/10 px-2.5 py-1.5 text-[11px] font-semibold text-[#FDE68A] hover:bg-[#F6C453]/20"
              title="Check if overdue high/critical issues have escalated"
            >
              <AlertTriangle className="h-3.5 w-3.5" />
              <span>Escalation Check</span>
            </button>
          </div>
        </div>
      </div>

      {scenariosQuery.error ? <ErrorBanner error={scenariosQuery.error} /> : null}
      {generateMutation.error ? <ErrorBanner error={generateMutation.error} /> : null}
      {discussMutation.error ? <ErrorBanner error={discussMutation.error} /> : null}
      {resolveMutation.error ? <ErrorBanner error={resolveMutation.error} /> : null}

      {/* Scenario Selector Strip */}
      <div className="flex gap-1.5 overflow-x-auto pb-1">
        {events.map((ev) => (
          <button
            key={ev.id}
            type="button"
            onClick={() => {
              setSelectedId(ev.id);
              setLastReasoningNote(null);
            }}
            className={`shrink-0 rounded-xl border px-2.5 py-1.5 text-left text-[11px] transition ${
              activeEvent?.id === ev.id
                ? 'border-[#37D6C0] bg-[#37D6C0]/15 text-[#F5F7FF]'
                : 'border-white/10 bg-white/5 text-[#9BA9C2] hover:border-white/25'
            }`}
          >
            <div className="flex items-center gap-1.5">
              <span className="font-bold">{ev.department}</span>
              <Badge variant={ev.status === 'resolved' ? 'teal' : severityVariant(ev.severity)}>
                {ev.status}
              </Badge>
            </div>
            <p className="mt-0.5 max-w-[180px] truncate text-[10px] opacity-85">{ev.title}</p>
          </button>
        ))}
      </div>

      {/* Resolution Outcome Banner */}
      {lastResolution ? (
        <div className="rounded-2xl border border-[#39D9A5]/50 bg-[#10B981]/15 p-3 text-[#ECFDF5]">
          <p className="flex items-center gap-1.5 font-bold">
            <CheckCircle2 className="h-4 w-4 text-[#39D9A5]" />
            <span>Decision Applied to Live Simulation (+{lastResolution.xp_awarded} XP)</span>
          </p>
          <p className="mt-1 text-[11px]">
            Updated Cash: <strong>₹{Number(lastResolution.updated_cash_balance).toLocaleString('en-IN')}</strong> ·
            Revenue: <strong>₹{Number(lastResolution.updated_revenue).toLocaleString('en-IN')}</strong> ·
            Customers: <strong>{lastResolution.updated_active_customers}</strong> ·
            Morale: <strong>{lastResolution.updated_team_morale}%</strong>
          </p>
          <p className="mt-1.5 text-[11px] text-[#A7F3D0]">
            <strong>What You Learned:</strong> {lastResolution.learning_feedback}
          </p>
          {lastResolution.recommended_learning_activity ? (
            <div className="mt-2 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#8B7CFF]/40 bg-[#8B7CFF]/15 px-2.5 py-1.5 text-[11px] text-[#E0E7FF]">
              <span>
                <strong>Next Concept ({lastResolution.recommended_learning_activity.concept}):</strong>{' '}
                {lastResolution.recommended_learning_activity.reason}
              </span>
              <Link
                to={lastResolution.recommended_learning_activity.route_path}
                className="shrink-0 rounded-lg bg-[#8B7CFF]/30 px-2.5 py-0.5 font-bold text-white hover:bg-[#8B7CFF]/45"
              >
                {lastResolution.recommended_learning_activity.route_label}
              </Link>
            </div>
          ) : null}
          {lastResolution.unlocked_opportunity ? (
            <div className="mt-2 flex items-center justify-between rounded-xl border border-[#F6C453]/40 bg-[#F6C453]/15 px-2.5 py-1.5 text-[11px] text-[#FDE68A]">
              <span className="flex items-center gap-1 font-semibold">
                <Sparkles className="h-3.5 w-3.5" />
                Opportunity Unlocked: {lastResolution.unlocked_opportunity.title}
              </span>
              <button
                type="button"
                onClick={() => setSelectedId(lastResolution.unlocked_opportunity!.id)}
                className="rounded-lg bg-[#F6C453]/25 px-2 py-0.5 font-bold hover:bg-[#F6C453]/35"
              >
                Open
              </button>
            </div>
          ) : null}
        </div>
      ) : null}

      {/* Active Scenario Workspace */}
      {activeEvent ? (
        <div className="space-y-3 rounded-2xl border border-white/10 bg-white/[0.03] p-3.5">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <div className="flex flex-wrap items-center gap-1.5">
                <Badge variant={severityVariant(activeEvent.severity)}>{activeEvent.severity.toUpperCase()}</Badge>
                <Badge variant="indigo">{activeEvent.difficulty}</Badge>
                <Badge variant="teal">{activeEvent.stakeholder_type}</Badge>
                {activeEvent.customer_personality ? (
                  <Badge variant="amber">{activeEvent.customer_personality.replace(/_/g, ' ')}</Badge>
                ) : null}
              </div>
              <h3 className="mt-1.5 text-sm font-bold text-[#F5F7FF]">{activeEvent.title}</h3>
              <p className="text-[11px] text-[#9BA9C2]">
                {activeEvent.stakeholder_name} · {activeEvent.stakeholder_role} ({activeEvent.department})
              </p>
            </div>
          </div>

          <div className="rounded-xl border border-white/10 bg-[#0B1020]/70 p-2.5 text-[11px] text-[#E2E8F0]">
            <p>{activeEvent.situation}</p>
            <p className="mt-1.5 text-[#FDE68A]">
              <strong>Why it matters:</strong> {activeEvent.why_it_matters}
            </p>
          </div>

          {/* Multi-turn Conversation Thread */}
          <div className="space-y-2">
            <p className="flex items-center gap-1 text-[11px] font-bold text-[#CBD5E1]">
              <MessageSquare className="h-3.5 w-3.5 text-[#37D6C0]" />
              <span>Stakeholder Conversation ({activeEvent.conversation_json.length} turns)</span>
            </p>
            <div className="max-h-56 space-y-2 overflow-y-auto pr-1">
              {activeEvent.conversation_json.map((turn, idx) => {
                const src = aiSourceLabel(turn.ai_source);
                const isFounder = turn.speaker_type === 'founder';
                return (
                  <div
                    key={idx}
                    className={`rounded-xl border p-2.5 text-[11px] ${
                      isFounder
                        ? 'ml-5 border-[#37D6C0]/30 bg-[#37D6C0]/10 text-[#F5F7FF]'
                        : 'mr-3 border-white/10 bg-white/5 text-[#E2E8F0]'
                    }`}
                  >
                    <div className="mb-1 flex items-center justify-between gap-2 text-[10px] text-[#9BA9C2]">
                      <span className="font-bold text-[#F5F7FF]">
                        {turn.speaker_name} · {turn.speaker_role}
                      </span>
                      <Badge variant={src.variant}>{src.label}</Badge>
                    </div>
                    <p>{turn.message}</p>
                    {turn.follow_up_question && !isFounder ? (
                      <p className="mt-1 font-semibold text-[#BAE6FD]">
                        Follow-up: {turn.follow_up_question}
                      </p>
                    ) : null}
                  </div>
                );
              })}
            </div>
          </div>

          {lastReasoningNote ? (
            <div className="rounded-xl border border-[#8B7CFF]/40 bg-[#8B7CFF]/15 p-2.5 text-[11px] text-[#E0E7FF]">
              <strong>Advisor Feedback:</strong> {lastReasoningNote}
            </div>
          ) : null}

          {/* Discuss Input (when unresolved) */}
          {activeEvent.status !== 'resolved' ? (
            <>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (discussInput.trim().length < 3) return;
                  discussMutation.mutate({ eventId: activeEvent.id, message: discussInput.trim() });
                }}
                className="flex gap-2"
              >
                <input
                  type="text"
                  value={discussInput}
                  onChange={(e) => setDiscussInput(e.target.value)}
                  placeholder="Ask a question or challenge the stakeholder before deciding..."
                  className="flex-1 rounded-xl border border-white/15 bg-[#0B1020] px-3 py-2 text-xs text-[#F5F7FF] placeholder-[#64748B]"
                />
                <GlowButton
                  type="submit"
                  variant="secondary"
                  className="px-3 py-2 text-xs"
                  disabled={discussMutation.isPending || discussInput.trim().length < 3}
                >
                  <Send className="h-3.5 w-3.5" />
                  <span>{discussMutation.isPending ? 'Sending...' : 'Discuss'}</span>
                </GlowButton>
              </form>

              {/* Decision Approaches */}
              <div className="space-y-2 pt-1">
                <p className="flex items-center gap-1 text-[11px] font-bold text-[#FDE68A]">
                  <Zap className="h-3.5 w-3.5" />
                  <span>Choose a Decision Approach (Applies Real Simulation Consequences)</span>
                </p>
                {activeEvent.options_json.map((opt) => (
                  <div
                    key={opt.option_key}
                    className="rounded-xl border border-white/10 bg-[#0B1020]/70 p-2.5 transition hover:border-[#37D6C0]/45"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-bold text-[#F5F7FF]">{opt.label}</p>
                        <p className="mt-0.5 text-[11px] text-[#9BA9C2]">{opt.description}</p>
                      </div>
                      <GlowButton
                        variant="primary"
                        className="shrink-0 px-2.5 py-1 text-[11px]"
                        disabled={resolveMutation.isPending}
                        onClick={() =>
                          resolveMutation.mutate({ eventId: activeEvent.id, option_key: opt.option_key })
                        }
                      >
                        <span>{resolveMutation.isPending ? 'Applying...' : 'Execute'}</span>
                      </GlowButton>
                    </div>
                  </div>
                ))}

                {/* Custom Founder Decision */}
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    if (customPlan.trim().length < 8) return;
                    resolveMutation.mutate({ eventId: activeEvent.id, custom_response: customPlan.trim() });
                  }}
                  className="space-y-1.5 rounded-xl border border-white/10 bg-white/[0.02] p-2.5"
                >
                  <label className="block text-[11px] font-semibold text-[#CBD5E1]">
                    Or Submit Your Own Custom Founder Decision
                  </label>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={customPlan}
                      onChange={(e) => setCustomPlan(e.target.value)}
                      placeholder="Describe your custom executive plan (include budget, owner, or customer action)..."
                      className="flex-1 rounded-xl border border-white/15 bg-[#0B1020] px-3 py-1.5 text-xs text-[#F5F7FF] placeholder-[#64748B]"
                    />
                    <GlowButton
                      type="submit"
                      variant="secondary"
                      className="px-3 py-1.5 text-[11px]"
                      disabled={resolveMutation.isPending || customPlan.trim().length < 8}
                    >
                      <span>Apply Custom</span>
                    </GlowButton>
                  </div>
                </form>
              </div>
            </>
          ) : (
            <div className="rounded-xl border border-[#39D9A5]/35 bg-[#10B981]/10 p-2.5 text-[11px] text-[#D1FAE5]">
              <p className="font-bold">Resolved — Learning Takeaway</p>
              <p className="mt-0.5">{activeEvent.learning_feedback}</p>
              <p className="mt-1 text-[10px] opacity-85">
                Cash Delta: ₹{Number(activeEvent.cash_delta_inr).toLocaleString('en-IN')} · Revenue Delta: ₹
                {Number(activeEvent.revenue_delta_inr).toLocaleString('en-IN')}
              </p>
            </div>
          )}
        </div>
      ) : null}
    </div>
  );
}
