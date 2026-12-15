import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, CheckCircle2, RefreshCw, Shield, Users } from 'lucide-react';
import { crisisApi } from '../api/services';
import { MiniatureBoardroomScene } from '../components/three/environments/MiniatureBoardroomScene';
import type { CharacterRole } from '../components/three/characters/CharacterSystem';
import {
  Badge,
  Card,
  EmptyState,
  ErrorBanner,
  InfoCallout,
  LoadingBlock,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatINR, formatLabel, makeIdempotencyKey } from '../lib/format';
import type { CrisisResponseExecutionResponse } from '../types/api';

export function BoardroomCrisisPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();

  const [selectedCrisisId, setSelectedCrisisId] = useState<string | null>(null);
  const [activeSpeakerRole, setActiveSpeakerRole] = useState<CharacterRole>('cfo');
  const [selectedOptionCode, setSelectedOptionCode] = useState<string>('');
  const [reasoning, setReasoning] = useState('');
  const [lastExecution, setLastExecution] = useState<CrisisResponseExecutionResponse | null>(null);

  const activeQuery = useQuery({
    queryKey: ['crises-active', sessionId],
    queryFn: () => crisisApi.listActive(sessionId!),
    enabled: Boolean(sessionId),
  });

  const historyQuery = useQuery({
    queryKey: ['crises-history', sessionId],
    queryFn: () => crisisApi.listHistory(sessionId!),
    enabled: Boolean(sessionId),
  });

  const activeCrises = activeQuery.data ?? [];
  const allHistory = historyQuery.data ?? [];
  const effectiveCrisisId = selectedCrisisId || activeCrises[0]?.id || allHistory[0]?.id || null;

  const detailQuery = useQuery({
    queryKey: ['crisis-detail', effectiveCrisisId],
    queryFn: () => crisisApi.getDetail(effectiveCrisisId!),
    enabled: Boolean(effectiveCrisisId),
  });

  const detectMutation = useMutation({
    mutationFn: () => crisisApi.detect(sessionId!),
    onSuccess: async (res) => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['crises-active', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['crises-history', sessionId] }),
      ]);
      if (res.active_crises[0]) {
        setSelectedCrisisId(res.active_crises[0].id);
      }
    },
  });

  const respondMutation = useMutation({
    mutationFn: () =>
      crisisApi.respond(effectiveCrisisId!, {
        option_code: selectedOptionCode,
        reasoning: reasoning.trim(),
        idempotency_key: makeIdempotencyKey('crisis'),
      }),
    onSuccess: async (res) => {
      setLastExecution(res);
      setReasoning('');
      setSelectedOptionCode('');
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['crises-active', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['crises-history', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['crisis-detail', effectiveCrisisId] }),
        queryClient.invalidateQueries({ queryKey: ['session', sessionId] }),
        queryClient.invalidateQueries({ queryKey: ['state', sessionId] }),
      ]);
    },
  });

  if (activeQuery.isLoading || historyQuery.isLoading) {
    return <LoadingBlock label="Checking QuickBite Boardroom Crisis status..." />;
  }

  const detail = detailQuery.data ?? null;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 border-b border-[#C9E4DE] pb-5 sm:flex-row sm:items-end">
        <div>
          <Badge variant="rose">
            <AlertTriangle className="h-3.5 w-3.5" />
            <span>Boardroom Crisis · Deterministic Risk Detection</span>
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">Executive Boardroom</h1>
          <p className="mt-1 text-sm text-[#6F8582]">
            Crises trigger deterministically from your real business metrics (capacity bottlenecks, cash pressure, satisfaction drops, or burnout).
          </p>
        </div>

        <button
          type="button"
          disabled={detectMutation.isPending}
          onClick={() => detectMutation.mutate()}
          className="inline-flex items-center gap-2 rounded-lg bg-[#087F80] text-[#073B3A] font-bold px-4 py-2 text-xs font-semibold text-[#FFFFFF] hover:bg-[#087F80] disabled:opacity-60"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${detectMutation.isPending ? 'animate-spin' : ''}`} />
          <span>{detectMutation.isPending ? 'Evaluating Triggers...' : 'Run Crisis Detection'}</span>
        </button>
      </div>

      {detectMutation.error ? <ErrorBanner error={detectMutation.error} /> : null}
      {respondMutation.error ? <ErrorBanner error={respondMutation.error} /> : null}
      {lastExecution ? (
        <SuccessBanner
          message={`Crisis response recorded (${formatLabel(lastExecution.response.outcome_status)}). Cost incurred: ${formatINR(
            lastExecution.response.cost_incurred,
          )}. New cash balance: ${formatINR(lastExecution.business_state.cash_balance)}.`}
        />
      ) : null}

      {allHistory.length === 0 ? (
        <div className="space-y-6">
          <MiniatureBoardroomScene
            headline="Executive Boardroom · All Metrics Healthy"
            severity="low"
            activeSpeakerRole={activeSpeakerRole}
            onSelectExecutive={setActiveSpeakerRole}
            metrics={[
              'Crisis Status: Clear',
              'Executive Team: 6 Seated & Ready',
              'Click any executive below to preview',
              'Run Crisis Detection after turns',
            ]}
            height={340}
          />
          <EmptyState
            title="No crises triggered yet"
            description="Your startup metrics are currently within healthy thresholds, or you haven't run crisis detection after recent turns yet."
            action={
              <button
                type="button"
                onClick={() => detectMutation.mutate()}
                className="rounded-lg bg-[#FFFFFF] px-4 py-2 text-xs font-semibold text-[#172C2B] hover:bg-indigo-700"
              >
                Run Deterministic Crisis Check
              </button>
            }
          />
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-4">
          {/* Crisis Selector Sidebar */}
          <Card className="p-4 lg:col-span-1">
            <h2 className="text-xs font-bold uppercase tracking-wide text-[#6F8582]">
              Crises ({allHistory.length})
            </h2>
            <div className="mt-3 space-y-2">
              {allHistory.map((c) => {
                const selected = c.id === effectiveCrisisId;
                return (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => setSelectedCrisisId(c.id)}
                    className={`w-full rounded-lg border p-3 text-left text-xs transition-all ${
                      selected ? 'border-[#12B8AE]/45 bg-[#DDF8F2]' : 'border-[#C9E4DE] hover:bg-[#FFFFFF]'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-1">
                      <span className="font-bold text-[#172C2B] truncate">{c.title}</span>
                    </div>
                    <div className="mt-1.5 flex items-center gap-1.5">
                      <Badge variant={c.status === 'resolved' ? 'emerald' : 'rose'}>
                        {formatLabel(c.status)}
                      </Badge>
                      <span className="text-[11px] text-[#6F8582]">T{c.triggered_turn}</span>
                    </div>
                  </button>
                );
              })}
            </div>
          </Card>

          {/* Active Crisis Briefing, 5 Executive Perspectives, Options */}
          <div className="space-y-6 lg:col-span-3">
            {detailQuery.isLoading || !detail ? (
              <LoadingBlock label="Loading Boardroom Report and stakeholder perspectives..." />
            ) : (
              <>
                {/* Realistic 3D Miniature Executive Boardroom synchronized with live crisis & speaker */}
                <MiniatureBoardroomScene
                  headline={detail.boardroom_report?.headline || detail.title}
                  severity={detail.severity}
                  activeSpeakerRole={activeSpeakerRole}
                  onSelectExecutive={setActiveSpeakerRole}
                  metrics={[
                    `Status: ${formatLabel(detail.status)} · ${formatLabel(detail.severity)}`,
                    `Triggered Turn: ${detail.triggered_turn}`,
                    `Perspectives: ${detail.stakeholder_perspectives.length} Executives`,
                    `Response Options: ${detail.response_options.length}`,
                  ]}
                  height={330}
                />

                <Card className="p-6">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Badge variant={detail.status === 'resolved' ? 'emerald' : 'rose'}>
                        {formatLabel(detail.status)}
                      </Badge>
                      <Badge variant="amber">{formatLabel(detail.severity)} Severity</Badge>
                      {detail.category ? <Badge variant="slate">{formatLabel(detail.category)}</Badge> : null}
                    </div>
                    <span className="text-xs text-[#6F8582]">Triggered Turn {detail.triggered_turn}</span>
                  </div>
                  <h2 className="mt-3 text-xl font-bold text-[#172C2B]">
                    {detail.boardroom_report?.headline || detail.title}
                  </h2>
                  <p className="mt-2 text-sm text-[#172C2B]">
                    {detail.boardroom_report?.crisis_summary || detail.description}
                  </p>

                  {detail.boardroom_report?.business_risks.length ? (
                    <div className="mt-4 rounded-xl bg-[#F43F5E]/10 p-4">
                      <p className="text-xs font-bold uppercase tracking-wide text-[#F43F5E]">Business Risks</p>
                      <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs text-[#FECDD3]">
                        {detail.boardroom_report.business_risks.map((risk, i) => (
                          <li key={i}>{risk}</li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                </Card>

                {/* Five Structured Executive Perspectives (explicitly NOT AI agents) */}
                <Card className="p-6">
                  <div className="flex items-center gap-2">
                    <Users className="h-5 w-5 text-[#087F80]" />
                    <h3 className="text-base font-semibold text-[#172C2B]">
                      Executive Stakeholder Perspectives ({detail.stakeholder_perspectives.length})
                    </h3>
                  </div>
                  <div className="mt-2">
                    <InfoCallout title="Structured Business Perspectives (Deterministic)">
                      These CFO, COO, CMO, HR, and Technology briefings are structured departmental perspectives generated from your persisted QuickBite metrics — separate from VentureVerse&apos;s three AI learning agents.
                    </InfoCallout>
                  </div>
                  <div className="mt-4 grid gap-3 sm:grid-cols-2">
                    {detail.stakeholder_perspectives.map((sp) => {
                      const rawRole = sp.stakeholder_role.toLowerCase();
                      const mappedRole: CharacterRole = rawRole.includes('cfo') || rawRole.includes('fin')
                        ? 'cfo'
                        : rawRole.includes('coo') || rawRole.includes('op')
                          ? 'coo'
                          : rawRole.includes('cmo') || rawRole.includes('mark')
                            ? 'cmo'
                            : rawRole.includes('hr') || rawRole.includes('people')
                              ? 'hr'
                              : rawRole.includes('cto') || rawRole.includes('tech')
                                ? 'cto'
                                : 'founder';
                      const isSpeaking = activeSpeakerRole === mappedRole;
                      return (
                        <button
                          key={sp.id}
                          type="button"
                          onClick={() => setActiveSpeakerRole(mappedRole)}
                          className={`rounded-xl border p-4 text-left transition ${
                            isSpeaking
                              ? 'border-[#12B8AE]/45 bg-[#DDF8F2] ring-1 ring-[#087F80]/40'
                              : 'border-[#C9E4DE] hover:border-[#C9E4DE]'
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-bold uppercase tracking-wide text-[#087F80]">
                              {sp.stakeholder_role.toUpperCase()} · {sp.stakeholder_name}
                            </span>
                            <Badge variant={sp.sentiment === 'critical' ? 'rose' : sp.sentiment === 'concerned' ? 'amber' : 'slate'}>
                              {formatLabel(sp.sentiment)}
                            </Badge>
                          </div>
                          <p className="mt-1.5 text-sm font-semibold text-[#172C2B]">{sp.title}</p>
                          <p className="mt-1 text-xs text-[#6F8582]">{sp.content}</p>
                        </button>
                      );
                    })}
                  </div>
                </Card>

                {/* Response Options or Persisted Consequences */}
                {detail.crisis_response ? (
                  <Card className="p-6">
                    <div className="flex items-center gap-2 text-[#087F80]">
                      <CheckCircle2 className="h-5 w-5" />
                      <h3 className="text-base font-semibold">Crisis Resolved — Persisted Consequences</h3>
                    </div>
                    <p className="mt-2 text-sm text-[#172C2B]">
                      <strong>Your reasoning:</strong> {detail.crisis_response.reasoning}
                    </p>
                    <p className="mt-2 text-xs text-[#6F8582]">
                      Outcome: <strong>{formatLabel(detail.crisis_response.outcome_status)}</strong> · Cost Incurred:{' '}
                      <strong>{formatINR(detail.crisis_response.cost_incurred)}</strong>
                    </p>
                  </Card>
                ) : (
                  <Card className="p-6">
                    <div className="mb-4 flex items-center gap-2">
                      <Shield className="h-5 w-5 text-[#087F80]" />
                      <h3 className="text-base font-semibold text-[#172C2B]">Choose Your Crisis Response Strategy</h3>
                    </div>

                    <div className="grid gap-3 md:grid-cols-2">
                      {detail.response_options.map((opt) => {
                        const active = selectedOptionCode === opt.option_code;
                        return (
                          <button
                            key={opt.id}
                            type="button"
                            onClick={() => setSelectedOptionCode(opt.option_code)}
                            className={`rounded-xl border p-4 text-left transition-all ${
                              active
                                ? 'border-[#FFFFFF] bg-[#DDF8F2] ring-2 ring-[#FFFFFF]/20'
                                : 'border-[#C9E4DE] hover:border-[#C9E4DE]'
                            }`}
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="text-sm font-bold text-[#172C2B]">{opt.title}</span>
                              <Badge variant={opt.risk_level === 'high' ? 'rose' : opt.risk_level === 'medium' ? 'amber' : 'emerald'}>
                                {formatLabel(opt.risk_level)} Risk
                              </Badge>
                            </div>
                            <p className="mt-1.5 text-xs text-[#6F8582]">{opt.description}</p>
                            <p className="mt-2 text-xs font-semibold text-[#172C2B]">
                              Estimated Cost: {formatINR(opt.estimated_cost)}
                            </p>
                          </button>
                        );
                      })}
                    </div>

                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        respondMutation.mutate();
                      }}
                      className="mt-4 space-y-3"
                    >
                      <div>
                        <label htmlFor="crisis-reason" className="block text-xs font-semibold uppercase text-[#6F8582]">
                          Boardroom Justification (minimum 10 characters)
                        </label>
                        <textarea
                          id="crisis-reason"
                          required
                          minLength={10}
                          rows={3}
                          value={reasoning}
                          onChange={(e) => setReasoning(e.target.value)}
                          placeholder="Explain why this response best balances financial survival, operations, and customer trust..."
                          className="mt-1 w-full rounded-lg border border-[#C9E4DE] px-3 py-2 text-sm"
                        />
                      </div>
                      <button
                        type="submit"
                        disabled={!selectedOptionCode || respondMutation.isPending}
                        className="rounded-lg bg-[#FFFFFF] px-5 py-2.5 text-sm font-semibold text-[#172C2B] hover:bg-indigo-700 disabled:opacity-60"
                      >
                        {respondMutation.isPending ? 'Executing Response...' : 'Execute Crisis Response'}
                      </button>
                    </form>
                  </Card>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
