import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowRight, Award, CheckCircle2, Compass, Lock, PlayCircle, Sparkles, Trophy } from 'lucide-react';
import { learnerApi, sessionApi } from '../api/services';
import { computePlayerProgression, GUIDED_JOURNEY_STAGES } from '../lib/guidedJourney';
import {
  AnimatedProgressBar,
  Badge,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  LoadingBlock,
} from '../components/ui/Primitives';

export function ProgressJourneyPage() {
  const progressQuery = useQuery({
    queryKey: ['learner-progress'],
    queryFn: () => learnerApi.getProgress(),
  });

  const sessionsQuery = useQuery({
    queryKey: ['sessions'],
    queryFn: () => sessionApi.list(),
  });

  if (progressQuery.isLoading || sessionsQuery.isLoading) {
    return <LoadingBlock label="Loading your persisted Progress Journey..." />;
  }

  if (progressQuery.error || sessionsQuery.error) {
    return <ErrorBanner error={progressQuery.error || sessionsQuery.error} />;
  }

  const sessions = sessionsQuery.data ?? [];
  const activeSession = sessions.find((s) => s.status !== 'completed') ?? sessions[0] ?? null;
  const prog = computePlayerProgression(progressQuery.data, sessions);
  const completedSet = new Set(prog.completedStageIds);
  const nextRoute = prog.nextStage.routeForSession(activeSession?.id ?? null);

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <GlassPanel elevated className="flex flex-col justify-between gap-5 rounded-3xl p-6 md:flex-row md:items-center">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="indigo">
              <Compass className="h-3.5 w-3.5" />
              <span>Progress Journey Map</span>
            </Badge>
            <span className="vv-gold-badge inline-flex items-center gap-1 rounded-full px-3 py-0.5 text-xs font-bold">
              <Trophy className="h-3.5 w-3.5" />
              Level {prog.level} · {prog.levelTitle} ({prog.xp} XP)
            </span>
          </div>
          <h1 className="text-2xl font-bold text-[#F5F7FF] sm:text-3xl">Your Entrepreneurship Adventure</h1>
          <p className="max-w-2xl text-sm text-[#9BA9C2]">
            Next recommended step: <strong className="text-[#37D6C0]">{prog.nextStage.title}</strong> —{' '}
            {prog.nextStage.whyItMatters}
          </p>
        </div>

        <div className="flex flex-col gap-3 sm:items-end">
          <div className="w-full sm:w-56">
            <AnimatedProgressBar
              label={`Journey ${prog.completionPercent}% Complete`}
              value={prog.completedStageIds.length}
              max={GUIDED_JOURNEY_STAGES.length}
              tone="teal"
            />
          </div>
          <Link to={nextRoute}>
            <GlowButton>
              <PlayCircle className="h-4 w-4" />
              <span>Continue Journey</span>
              <ArrowRight className="h-4 w-4" />
            </GlowButton>
          </Link>
        </div>
      </GlassPanel>

      {/* Visual Sequential Stages */}
      <div className="grid gap-4 md:grid-cols-2">
        {GUIDED_JOURNEY_STAGES.map((stage) => {
          const isCompleted = completedSet.has(stage.id);
          const isCurrent = prog.nextStage.id === stage.id;
          const prereqsMet = stage.prerequisites.every((p) => completedSet.has(p));
          const route = stage.routeForSession(activeSession?.id ?? null);

          return (
            <GlassPanel
              key={stage.id}
              className={`flex flex-col justify-between rounded-2xl p-5 ${
                isCurrent
                  ? 'border-[#8B7CFF]/70 bg-[#8B7CFF]/15 ring-1 ring-[#37D6C0]'
                  : isCompleted
                    ? 'border-[#39D9A5]/40 bg-[#39D9A5]/10'
                    : 'opacity-80'
              }`}
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-[#9BA9C2]">
                    Stage 0{stage.order}
                  </span>
                  {isCompleted ? (
                    <Badge variant="emerald">
                      <CheckCircle2 className="h-3 w-3" />
                      <span>Completed</span>
                    </Badge>
                  ) : isCurrent ? (
                    <Badge variant="indigo">
                      <Sparkles className="h-3 w-3" />
                      <span>Current Task</span>
                    </Badge>
                  ) : prereqsMet ? (
                    <Badge variant="teal">Available</Badge>
                  ) : (
                    <Badge variant="slate">
                      <Lock className="h-3 w-3" />
                      <span>Upcoming</span>
                    </Badge>
                  )}
                </div>
                <h2 className="text-base font-bold text-[#F5F7FF]">{stage.title}</h2>
                <p className="text-xs text-[#C5D1E8]">{stage.description}</p>
                <p className="text-[11px] text-[#9BA9C2]">
                  <strong>Verified by:</strong> {stage.completionEvidence}
                </p>
              </div>

              <div className="mt-4 border-t border-white/10 pt-3">
                <Link to={route}>
                  <GlowButton variant={isCurrent ? 'primary' : 'secondary'}>
                    <span>{isCompleted ? 'Revisit Stage' : stage.primaryActionLabel}</span>
                    <ArrowRight className="h-4 w-4" />
                  </GlowButton>
                </Link>
              </div>
            </GlassPanel>
          );
        })}
      </div>

      {/* Earned & Upcoming Badges */}
      <GlassPanel className="space-y-4 rounded-2xl p-6">
        <div className="flex items-center gap-2">
          <Award className="h-5 w-5 text-[#F6C453]" />
          <h2 className="text-base font-bold text-[#F5F7FF]">
            Verified Achievement Badges ({prog.badges.filter((b) => b.earned).length}/{prog.badges.length})
          </h2>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {prog.badges.map((b) => (
            <div
              key={b.id}
              className={`rounded-xl border p-3.5 text-xs ${
                b.earned
                  ? 'vv-gold-badge'
                  : 'border-white/10 bg-[#080D1C]/60 text-[#9BA9C2] opacity-70'
              }`}
            >
              <p className="font-bold">{b.label}</p>
              <p className="mt-1 opacity-85">{b.description}</p>
            </div>
          ))}
        </div>
      </GlassPanel>
    </div>
  );
}
