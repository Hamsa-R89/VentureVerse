import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowRight, CheckCircle2, Flag, Lock, PlayCircle } from 'lucide-react';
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

const MISSION_WORKSPACE_MAP: Record<string, { label: string; suffix: string }> = {
  M1_CONCEPT_MAP: { label: 'Open Connect the Dots', suffix: 'connect-the-dots' },
  M2_MARKETING_ARENA: { label: 'Open Marketing Arena', suffix: 'marketing-arena' },
  M3_BOARDROOM_CRISIS: { label: 'Open Boardroom Crisis', suffix: 'boardroom-crisis' },
  M4_REFLECTION_EVAL: { label: 'Open Reflections & Eval', suffix: 'reflections' },
};

export function MissionSelectionPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();
  const [selected, setSelected] = useState<MissionProgressItem | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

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
      await queryClient.invalidateQueries({ queryKey: ['missions', sessionId] });
      await queryClient.invalidateQueries({ queryKey: ['session', sessionId] });
    },
  });

  if (missionsQuery.isLoading) {
    return <LoadingBlock label="Loading ordered QuickBite mission map..." />;
  }

  if (missionsQuery.error) {
    return <ErrorBanner error={missionsQuery.error} onRetry={() => void missionsQuery.refetch()} />;
  }

  const missions = missionsQuery.data ?? [];
  const completedCount = missions.filter((m) => m.status === 'completed').length;
  const activeMission = selected || missions.find((m) => m.status === 'in_progress') || missions[0] || null;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 border-b border-white/10 pb-5 sm:flex-row sm:items-end">
        <div>
          <Badge variant="indigo">
            <Flag className="h-3.5 w-3.5" />
            <span>Mission Selection & Evidence-Gated Progression</span>
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-[#F5F7FF]">QuickBite Mission Map</h1>
          <p className="mt-1 text-sm text-[#9BA9C2]">
            Progress through ordered startup missions. Locked missions unlock strictly after PostgreSQL evidence verification on the backend.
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
        <ErrorBanner error={completeMutation.error} title="Backend objective verification failed" />
      ) : null}

      <InfoCallout title="Backend Evidence Gate">
        Missions can never be bypassed on the frontend. Clicking &ldquo;Verify &amp; Complete Mission&rdquo; validates your actual persisted decisions, campaigns, crises, and reflections in PostgreSQL.
      </InfoCallout>

      {/* Isometric Stepped Mission Node Map */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {missions.map((m) => {
          const isSelected = activeMission?.progress_id === m.progress_id;
          return (
            <button
              key={m.progress_id}
              type="button"
              onClick={() => setSelected(m)}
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
                    <Badge variant="indigo">
                      <PlayCircle className="h-3 w-3" />
                      <span>Active</span>
                    </Badge>
                  ) : (
                    <Badge variant="slate">
                      <Lock className="h-3 w-3" />
                      <span>Locked</span>
                    </Badge>
                  )}
                </div>
                <h2 className="mt-3 text-base font-bold text-[#F5F7FF]">{m.title}</h2>
                <p className="mt-1.5 text-xs text-[#9BA9C2] line-clamp-3">{m.description}</p>
              </div>
              <div className="mt-4 border-t border-white/10 pt-3 text-[11px] font-medium text-[#37D6C0]">
                Target Turn {m.target_turn} · {m.code}
              </div>
            </button>
          );
        })}
      </div>

      {/* Selected Mission Detail Inspector */}
      {activeMission ? (
        <GlassPanel elevated className="p-6">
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
              {MISSION_WORKSPACE_MAP[activeMission.code] && activeMission.status !== 'locked' ? (
                <Link
                  to={`/sessions/${sessionId}/${MISSION_WORKSPACE_MAP[activeMission.code]!.suffix}`}
                >
                  <GlowButton variant="secondary">
                    <span>{MISSION_WORKSPACE_MAP[activeMission.code]!.label}</span>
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
        </GlassPanel>
      ) : null}
    </div>
  );
}
