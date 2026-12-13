import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertCircle, ArrowRight, CheckCircle2, Flag, Lock, PlayCircle } from 'lucide-react';
import { sessionApi } from '../api/services';
import {
  AnimatedProgressBar,
  Badge,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  InfoCallout,
  LoadingBlock,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatDateTime } from '../lib/format';
import type { MissionProgressItem } from '../types/api';

const ROUTE_LABEL_MAP: Record<string, string> = {
  'decision-arena': 'Open Decision Arena',
  'marketing-arena': 'Open Marketing Arena',
  'boardroom-crisis': 'Open Boardroom Crisis',
  'connect-the-dots': 'Open Concept Connector',
  reflections: 'Open Reflections & Eval',
  finance: 'Open Finance Control',
};

export function MissionSelectionPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();
  const [selected, setSelected] = useState<MissionProgressItem | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const sessionQuery = useQuery({
    queryKey: ['session', sessionId],
    queryFn: () => sessionApi.get(sessionId!),
    enabled: Boolean(sessionId),
  });

  const missionsQuery = useQuery({
    queryKey: ['missions', sessionId],
    queryFn: () => sessionApi.listMissions(sessionId!),
    enabled: Boolean(sessionId),
  });

  const completeMutation = useMutation({
    mutationFn: (missionId: string) => sessionApi.completeMission(sessionId!, missionId),
    onSuccess: async (res) => {
      setNotice(
        res.next_mission
          ? `Mission "${res.completed_mission.title}" verified and completed! Unlocked "${res.next_mission.title}".`
          : `Mission "${res.completed_mission.title}" verified and completed!`,
      );
      setSelected(res.next_mission ?? res.completed_mission);
      await queryClient.invalidateQueries({ queryKey: ['missions', sessionId] });
      await queryClient.invalidateQueries({ queryKey: ['session', sessionId] });
    },
  });

  if (missionsQuery.isLoading) {
    return <LoadingBlock label="Loading ordered mission map & PostgreSQL evidence checklist..." />;
  }

  if (missionsQuery.error) {
    return <ErrorBanner error={missionsQuery.error} onRetry={() => void missionsQuery.refetch()} />;
  }

  const missions = missionsQuery.data ?? [];
  const completedCount = missions.filter((m) => m.status === 'completed').length;
  const activeMission =
    (selected ? missions.find((m) => m.progress_id === selected.progress_id) : null) ||
    missions.find((m) => m.status === 'in_progress') ||
    missions[0] ||
    null;

  const startupTitle = sessionQuery.data?.startup_name || 'Startup';
  const checks = activeMission?.objective_checks ?? [];
  const unmetChecks = checks.filter((c) => !c.is_met);
  const primaryRouteSuffix = unmetChecks[0]?.target_route_suffix || checks[0]?.target_route_suffix || 'decision-arena';

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 border-b border-white/10 pb-5 sm:flex-row sm:items-end">
        <div>
          <Badge variant="indigo">
            <Flag className="h-3.5 w-3.5" />
            <span>Mission Selection &amp; Evidence-Gated Progression</span>
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-[#F5F7FF]">{startupTitle} Mission Map</h1>
          <p className="mt-1 text-sm text-[#9BA9C2]">
            Every objective below is verified live against your persisted PostgreSQL decisions, campaigns, crises, and reflections.
          </p>
        </div>
        <div className="w-full sm:w-56">
          <AnimatedProgressBar
            label={`${completedCount} of ${missions.length} Completed`}
            value={completedCount}
            max={Math.max(1, missions.length)}
            tone="teal"
          />
        </div>
      </div>

      {notice ? <SuccessBanner message={notice} /> : null}
      {completeMutation.error ? (
        <ErrorBanner
          error={completeMutation.error}
          title="Mission objectives still incomplete — review the checklist below"
        />
      ) : null}

      <InfoCallout title="Live PostgreSQL Evidence Checklist">
        Before clicking &ldquo;Verify &amp; Complete Mission&rdquo;, inspect every objective below to see your current observed evidence, what is missing, and the exact workspace where you can complete it.
      </InfoCallout>

      {/* Stepped Mission Node Map */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {missions.map((m) => {
          const isSelected = activeMission?.progress_id === m.progress_id;
          return (
            <button
              key={m.progress_id}
              type="button"
              onClick={() => {
                setSelected(m);
                completeMutation.reset();
              }}
              className={`group relative flex flex-col justify-between rounded-2xl border p-5 text-left transition-all ${
                m.status === 'completed'
                  ? 'border-[#39D9A5]/45 bg-[#39D9A5]/10'
                  : m.status === 'in_progress'
                    ? 'border-[#8B7CFF]/60 bg-[#8B7CFF]/15 shadow-[0_0_24px_rgba(139,124,255,0.18)]'
                    : 'border-white/10 bg-[#111A2E]/70 opacity-75'
              } ${isSelected ? 'ring-2 ring-[#37D6C0]' : ''}`}
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-[#9BA9C2]">
                    Stage 0{m.sequence_order}
                  </span>
                  {m.status === 'completed' ? (
                    <Badge variant="emerald">
                      <CheckCircle2 className="h-3 w-3" />
                      <span>Done</span>
                    </Badge>
                  ) : m.status === 'in_progress' ? (
                    <Badge variant={m.ready_to_complete ? 'teal' : 'indigo'}>
                      <PlayCircle className="h-3 w-3" />
                      <span>{m.ready_to_complete ? 'Ready' : 'Active'}</span>
                    </Badge>
                  ) : (
                    <Badge variant="slate">
                      <Lock className="h-3 w-3" />
                      <span>Locked</span>
                    </Badge>
                  )}
                </div>
                <h2 className="mt-3 text-base font-bold text-[#F5F7FF]">{m.title}</h2>
                <p className="mt-1.5 line-clamp-3 text-xs text-[#9BA9C2]">{m.description}</p>
              </div>
              <div className="mt-4 border-t border-white/10 pt-3 text-[11px] font-medium text-[#37D6C0]">
                Target Turn {m.target_turn} · {m.code}
              </div>
            </button>
          );
        })}
      </div>

      {/* Selected Mission Detail & Live Objective Checklist */}
      {activeMission ? (
        <GlassPanel elevated className="space-y-5 p-6">
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-[#37D6C0]">
                Mission {activeMission.sequence_order} · {activeMission.code}
              </p>
              <h2 className="mt-1 text-xl font-bold text-[#F5F7FF]">{activeMission.title}</h2>
              <p className="mt-2 max-w-3xl text-sm text-[#9BA9C2]">{activeMission.description}</p>
              {activeMission.completed_at ? (
                <p className="mt-2 text-xs text-[#39D9A5]">
                  Completed on {formatDateTime(activeMission.completed_at)}
                </p>
              ) : null}
            </div>

            <div className="flex flex-wrap gap-2">
              {activeMission.status !== 'locked' ? (
                <Link to={`/sessions/${sessionId}/${primaryRouteSuffix}`}>
                  <GlowButton variant="secondary">
                    <span>{ROUTE_LABEL_MAP[primaryRouteSuffix] || 'Open Workspace'}</span>
                    <ArrowRight className="h-4 w-4" />
                  </GlowButton>
                </Link>
              ) : null}

              {activeMission.status === 'in_progress' ? (
                <GlowButton
                  type="button"
                  disabled={completeMutation.isPending}
                  onClick={() => {
                    setNotice(null);
                    completeMutation.mutate(activeMission.mission_id);
                  }}
                >
                  {completeMutation.isPending ? 'Verifying Evidence...' : 'Verify & Complete Mission'}
                </GlowButton>
              ) : null}
            </div>
          </div>

          {/* Granular Objective Checklist */}
          {checks.length > 0 ? (
            <div className="space-y-3 border-t border-white/10 pt-5">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-[#F5F7FF]">
                  Required Objectives ({checks.filter((c) => c.is_met).length}/{checks.length} Satisfied)
                </h3>
                {activeMission.ready_to_complete ? (
                  <Badge variant="emerald">All PostgreSQL evidence verified — ready to complete</Badge>
                ) : (
                  <Badge variant="amber">Complete missing objectives below first</Badge>
                )}
              </div>

              <div className="grid gap-3">
                {checks.map((check) => (
                  <div
                    key={check.key}
                    className={`rounded-xl border p-4 ${
                      check.is_met
                        ? 'border-[#39D9A5]/35 bg-[#39D9A5]/10'
                        : 'border-[#F6B94B]/35 bg-[#F6B94B]/10'
                    }`}
                  >
                    <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          {check.is_met ? (
                            <CheckCircle2 className="h-4 w-4 shrink-0 text-[#39D9A5]" />
                          ) : (
                            <AlertCircle className="h-4 w-4 shrink-0 text-[#F6B94B]" />
                          )}
                          <span className="text-sm font-semibold text-[#F5F7FF]">{check.label}</span>
                        </div>
                        <p className="text-xs text-[#C5D1E8]">
                          <strong>Observed:</strong> {check.current_value} · <strong>Required:</strong>{' '}
                          {check.required_value}
                        </p>
                        {!check.is_met ? (
                          <p className="text-xs text-[#FDE68A]">
                            <strong>Missing:</strong> {check.missing_explanation || check.required_action}
                          </p>
                        ) : null}
                      </div>

                      {!check.is_met && activeMission.status !== 'locked' ? (
                        <Link
                          to={`/sessions/${sessionId}/${check.target_route_suffix}`}
                          className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-white/15 bg-[#111A2E] px-3 py-1.5 text-xs font-medium text-[#37D6C0] hover:bg-white/10"
                        >
                          <span>{ROUTE_LABEL_MAP[check.target_route_suffix] || 'Go to Activity'}</span>
                          <ArrowRight className="h-3.5 w-3.5" />
                        </Link>
                      ) : null}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </GlassPanel>
      ) : null}
    </div>
  );
}
