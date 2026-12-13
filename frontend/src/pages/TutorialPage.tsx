import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  PauseCircle,
  PlayCircle,
  RefreshCw,
  Rocket,
  SkipForward,
} from 'lucide-react';
import { tutorialApi } from '../api/startups';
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
import { formatINR } from '../lib/format';

export function TutorialPage() {
  const queryClient = useQueryClient();
  const [notice, setNotice] = useState<string | null>(null);

  const tutorialQuery = useQuery({
    queryKey: ['quickbite-tutorial'],
    queryFn: tutorialApi.getQuickBite,
  });

  const startMutation = useMutation({
    mutationFn: tutorialApi.startQuickBite,
    onSuccess: (data) => {
      setNotice('QuickBite Bengaluru tutorial session is ready.');
      queryClient.setQueryData(['quickbite-tutorial'], data);
    },
  });

  const updateMutation = useMutation({
    mutationFn: tutorialApi.updateProgress,
    onSuccess: (data) => {
      queryClient.setQueryData(['quickbite-tutorial'], data);
    },
  });

  const restartMutation = useMutation({
    mutationFn: tutorialApi.restartQuickBite,
    onSuccess: (data) => {
      setNotice('Tutorial safely restarted with a fresh QuickBite session. Your earlier sessions and startups were preserved.');
      queryClient.setQueryData(['quickbite-tutorial'], data);
    },
  });

  if (tutorialQuery.isLoading) {
    return <LoadingBlock label="Loading Beginner Tutorial — QuickBite Bengaluru..." />;
  }

  if (tutorialQuery.error) {
    return <ErrorBanner error={tutorialQuery.error} onRetry={() => void tutorialQuery.refetch()} />;
  }

  const data = tutorialQuery.data!;
  const progress = data.progress;
  const sessionId = progress?.session_id ?? null;
  const activeLessonNum = progress?.current_lesson ?? 1;
  const activeLesson = data.lessons.find((l) => l.lesson_number === activeLessonNum) ?? data.lessons[0]!;
  const completedSet = new Set(progress?.completed_lessons_json ?? []);
  const skippedSet = new Set(progress?.skipped_lessons_json ?? []);
  const summary = data.completion_summary;
  const live = data.live_metrics;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 border-b border-white/10 pb-5 sm:flex-row sm:items-end">
        <div>
          <Badge variant="teal">
            <BookOpen className="h-3.5 w-3.5" />
            <span>Official Training Ground</span>
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-[#F5F7FF]">{data.title}</h1>
          <p className="mt-1 max-w-2xl text-sm text-[#9BA9C2]">{data.subtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {!progress ? (
            <GlowButton type="button" onClick={() => startMutation.mutate()} disabled={startMutation.isPending}>
              <PlayCircle className="h-4 w-4" />
              <span>{startMutation.isPending ? 'Starting...' : 'Start QuickBite Tutorial'}</span>
            </GlowButton>
          ) : (
            <>
              <GlowButton
                type="button"
                variant="secondary"
                onClick={() =>
                  updateMutation.mutate({
                    status: progress.status === 'paused' ? 'in_progress' : 'paused',
                  })
                }
                disabled={updateMutation.isPending}
              >
                {progress.status === 'paused' ? <PlayCircle className="h-4 w-4" /> : <PauseCircle className="h-4 w-4" />}
                <span>{progress.status === 'paused' ? 'Resume Tutorial' : 'Pause'}</span>
              </GlowButton>
              <GlowButton
                type="button"
                variant="secondary"
                onClick={() => restartMutation.mutate()}
                disabled={restartMutation.isPending}
              >
                <RefreshCw className="h-4 w-4" />
                <span>{restartMutation.isPending ? 'Restarting...' : 'Safe Restart'}</span>
              </GlowButton>
            </>
          )}
          <Link to="/startup-studio">
            <GlowButton>
              <Rocket className="h-4 w-4" />
              <span>Create My Own Startup</span>
            </GlowButton>
          </Link>
        </div>
      </div>

      {notice ? <SuccessBanner message={notice} /> : null}
      {startMutation.error ? <ErrorBanner error={startMutation.error} /> : null}
      {updateMutation.error ? <ErrorBanner error={updateMutation.error} /> : null}
      {restartMutation.error ? <ErrorBanner error={restartMutation.error} /> : null}

      {/* Progress & Live Persisted QuickBite Metrics */}
      <div className="grid gap-4 md:grid-cols-3">
        <GlassPanel className="p-5">
          <AnimatedProgressBar
            label={`Tutorial Progress (${summary.lessons_completed_count}/${summary.total_lessons} Lessons)`}
            value={summary.lessons_completed_count}
            max={summary.total_lessons}
            tone="teal"
          />
          <p className="mt-2 text-xs text-[#9BA9C2]">
            Status: <strong className="text-[#F5F7FF]">{progress?.status ?? 'not_started'}</strong> · Restarts:{' '}
            {progress?.restart_count ?? 0}
          </p>
        </GlassPanel>

        <GlassPanel className="p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#9BA9C2]">Live Persisted Cash</p>
          <p className="mt-1 text-xl font-bold text-[#39D9A5]">
            {live.cash_balance ? formatINR(String(live.cash_balance)) : '₹5,00,000'}
          </p>
          <p className="mt-1 text-xs text-[#9BA9C2]">
            Turn {String(live.turn_number ?? 1)} · Active Customers: {String(live.active_customers ?? 150)}
          </p>
        </GlassPanel>

        <GlassPanel className="p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#9BA9C2]">Verified Activity</p>
          <p className="mt-1 text-sm font-semibold text-[#F5F7FF]">
            {summary.decisions_executed} Decisions · {summary.missions_completed} Missions · {summary.concepts_practiced}{' '}
            Concept Maps
          </p>
          <p className="mt-1 text-xs text-[#9BA9C2]">
            Fulfilment: {String(live.fulfilment_rate ?? '100.00')}% · Satisfaction:{' '}
            {String(live.customer_satisfaction ?? '72.00')}
          </p>
        </GlassPanel>
      </div>

      {/* 9-Lesson Selector + Active Lesson Panel */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-2 lg:col-span-4">
          {data.lessons.map((lesson) => {
            const done = completedSet.has(lesson.lesson_number);
            const skipped = skippedSet.has(lesson.lesson_number);
            const isCurrent = lesson.lesson_number === activeLesson.lesson_number;
            return (
              <button
                key={lesson.lesson_number}
                type="button"
                onClick={() => updateMutation.mutate({ current_lesson: lesson.lesson_number })}
                className={`flex w-full items-center justify-between rounded-xl border px-3.5 py-2.5 text-left text-xs transition-all ${
                  isCurrent
                    ? 'border-[#8B7CFF] bg-[#8B7CFF]/15 text-[#F5F7FF]'
                    : done
                      ? 'border-[#39D9A5]/35 bg-[#39D9A5]/10 text-[#E2E8F0]'
                      : 'border-white/10 bg-[#111A2E]/70 text-[#9BA9C2] hover:bg-white/5'
                }`}
              >
                <span className="font-medium">{lesson.title}</span>
                {done ? (
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-[#39D9A5]" />
                ) : skipped ? (
                  <Badge variant="slate">Skipped</Badge>
                ) : null}
              </button>
            );
          })}
        </div>

        <GlassPanel elevated className="space-y-5 p-6 lg:col-span-8">
          <div>
            <Badge variant="indigo">Lesson {activeLesson.lesson_number} of 9</Badge>
            <h2 className="mt-2 text-xl font-bold text-[#F5F7FF]">{activeLesson.title}</h2>
            <p className="mt-1 text-sm text-[#9BA9C2]">{activeLesson.summary}</p>
          </div>

          <div className="flex flex-wrap gap-2">
            {activeLesson.concepts_covered.map((c) => (
              <Badge key={c} variant="teal">
                {c}
              </Badge>
            ))}
          </div>

          <ul className="space-y-2 text-sm text-[#D6E0F5]">
            {activeLesson.guidance_points.map((pt) => (
              <li key={pt} className="flex gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#37D6C0]" />
                <span>{pt}</span>
              </li>
            ))}
          </ul>

          {/* 7-Point Pre-Decision Guide (Lesson 3) */}
          {activeLesson.decision_guides.length > 0 ? (
            <div className="space-y-3 border-t border-white/10 pt-4">
              <h3 className="text-sm font-semibold text-[#F5F7FF]">Pre-Decision Walkthrough Guide</h3>
              {activeLesson.decision_guides.map((g) => (
                <div key={g.decision_name} className="rounded-xl border border-white/10 bg-[#0B1020]/60 p-4 text-xs space-y-1.5">
                  <p className="text-sm font-semibold text-[#37D6C0]">{g.decision_name}</p>
                  <p><strong>What it means:</strong> {g.meaning}</p>
                  <p><strong>Why needed:</strong> {g.why_needed}</p>
                  <p><strong>Cost:</strong> {g.cost_impact}</p>
                  <p><strong>If wrong:</strong> {g.wrong_decision_risk}</p>
                  <p><strong>Affected metrics:</strong> {g.affected_metrics.join(', ')}</p>
                  <p><strong>Where to execute:</strong> {g.where_to_execute}</p>
                  <p><strong>How to verify:</strong> {g.how_to_verify}</p>
                </div>
              ))}
            </div>
          ) : null}

          <div className="flex flex-wrap items-center gap-3 border-t border-white/10 pt-4">
            {sessionId ? (
              <Link to={`/sessions/${sessionId}/${activeLesson.target_route_suffix}`}>
                <GlowButton variant="secondary">
                  <span>{activeLesson.target_action_label}</span>
                  <ArrowRight className="h-4 w-4" />
                </GlowButton>
              </Link>
            ) : (
              <GlowButton type="button" onClick={() => startMutation.mutate()}>
                <PlayCircle className="h-4 w-4" />
                <span>Launch Tutorial Session First</span>
              </GlowButton>
            )}

            <GlowButton
              type="button"
              onClick={() => updateMutation.mutate({ complete_lesson: activeLesson.lesson_number })}
              disabled={updateMutation.isPending}
            >
              <CheckCircle2 className="h-4 w-4" />
              <span>Mark Lesson Complete &amp; Next</span>
            </GlowButton>

            <GlowButton
              type="button"
              variant="secondary"
              onClick={() => updateMutation.mutate({ skip_lesson: activeLesson.lesson_number })}
              disabled={updateMutation.isPending}
            >
              <SkipForward className="h-4 w-4" />
              <span>Skip Optional</span>
            </GlowButton>
          </div>
        </GlassPanel>
      </div>

      {/* Completion Summary & Graduation CTA */}
      <InfoCallout title="Tutorial Completion & Next Step">
        Completed {summary.lessons_completed_count}/{summary.total_lessons} lessons · {summary.decisions_executed}{' '}
        decisions executed · {summary.missions_completed} missions verified. Ready to build your own company in SaaS,
        FinTech, EdTech, E-commerce, AgriTech, or any custom industry? Open{' '}
        <Link to="/startup-studio" className="font-semibold text-[#37D6C0] underline">
          Startup Idea Studio
        </Link>
        .
      </InfoCallout>
    </div>
  );
}
