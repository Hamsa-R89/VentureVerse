import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowRight, CheckCircle2, Compass, Play, Rocket, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { learnerApi, scenarioApi, sessionApi } from '../api/services';
import { AICharacterCard } from '../components/ai/AICharacterCard';
import {
  Badge,
  EmptyState,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  LoadingBlock,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatDateTime, formatINR, formatLabel } from '../lib/format';
import type { LearningJourney } from '../types/api';

export function OnboardingPage() {
  const { user, profile, refreshProfile } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const persistedJourney =
    typeof profile?.metadata_json?.selected_journey === 'string'
      ? profile.metadata_json.selected_journey
      : null;

  const [selectedJourney, setSelectedJourney] = useState<string>(persistedJourney || 'connect_the_dots');
  const [institution, setInstitution] = useState(profile?.institution ?? '');
  const [experienceLevel, setExperienceLevel] = useState<'beginner' | 'intermediate' | 'advanced'>(
    profile?.experience_level ?? 'beginner',
  );
  const [learningGoals, setLearningGoals] = useState(profile?.learning_goals ?? '');
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const journeysQuery = useQuery({
    queryKey: ['journeys'],
    queryFn: () => scenarioApi.listJourneys(),
  });

  const scenariosQuery = useQuery({
    queryKey: ['scenarios'],
    queryFn: () => scenarioApi.listScenarios(),
  });

  const sessionsQuery = useQuery({
    queryKey: ['sessions'],
    queryFn: () => sessionApi.list(),
  });

  const saveOnboardingMutation = useMutation({
    mutationFn: () =>
      learnerApi.updateMe({
        institution: institution.trim() || null,
        experience_level: experienceLevel,
        learning_goals: learningGoals.trim() || null,
        metadata_json: {
          ...(profile?.metadata_json ?? {}),
          selected_journey: selectedJourney,
          onboarding_completed: true,
        },
      }),
    onSuccess: async () => {
      await refreshProfile();
      setSavedNotice('Learner onboarding preferences and journey selection saved to your profile.');
    },
  });

  const createSessionMutation = useMutation({
    mutationFn: async (scenarioSlug: string) => {
      await learnerApi.updateMe({
        institution: institution.trim() || null,
        experience_level: experienceLevel,
        learning_goals: learningGoals.trim() || null,
        metadata_json: {
          ...(profile?.metadata_json ?? {}),
          selected_journey: selectedJourney,
          onboarding_completed: true,
        },
      });
      return sessionApi.create(scenarioSlug);
    },
    onSuccess: async (session) => {
      await refreshProfile();
      await queryClient.invalidateQueries({ queryKey: ['sessions'] });
      navigate(`/sessions/${session.id}/hub`);
    },
  });

  const resumeSessionMutation = useMutation({
    mutationFn: (sessionId: string) => sessionApi.resume(sessionId),
    onSuccess: (session) => {
      navigate(`/sessions/${session.id}/hub`);
    },
  });

  if (journeysQuery.isLoading || scenariosQuery.isLoading || sessionsQuery.isLoading) {
    return <LoadingBlock label="Loading scenarios, journeys, and sessions..." />;
  }

  const queryError = journeysQuery.error || scenariosQuery.error || sessionsQuery.error;
  if (queryError) {
    return (
      <ErrorBanner
        error={queryError}
        onRetry={() => {
          void journeysQuery.refetch();
          void scenariosQuery.refetch();
          void sessionsQuery.refetch();
        }}
      />
    );
  }

  const journeys = journeysQuery.data ?? [];
  const scenarios = scenariosQuery.data ?? [];
  const sessions = sessionsQuery.data ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-8">
      <div className="border-b border-white/10 pb-6">
        <Badge variant="indigo">
          <Compass className="h-3.5 w-3.5" />
          <span>Learner Onboarding &amp; Learning Journeys</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#F5F7FF] sm:text-3xl">
          Welcome, {user?.full_name}
        </h1>
        <p className="mt-1 text-sm text-[#9BA9C2]">
          Configure your profile, select your starting learning journey, and launch or resume QuickBite Bengaluru.
        </p>
      </div>

      <AICharacterCard
        agent="business_mentor"
        status="ready"
        compact
        message="Choose your learning goals and preferred journey below. Every preference is persisted to PostgreSQL and shapes your VentureVerse workspace."
      />

      {/* Step 1: Learner Setup */}
      <GlassPanel elevated className="p-6">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-[#F5F7FF]">1. Learner Setup</h2>
            <p className="text-xs text-[#9BA9C2]">
              Saved directly to your PostgreSQL learner profile for personalized progress tracking.
            </p>
          </div>
          {profile?.metadata_json?.onboarding_completed ? (
            <Badge variant="emerald">
              <CheckCircle2 className="h-3.5 w-3.5" />
              <span>Configured</span>
            </Badge>
          ) : null}
        </div>

        {savedNotice ? (
          <div className="mt-4">
            <SuccessBanner message={savedNotice} />
          </div>
        ) : null}
        {saveOnboardingMutation.error ? (
          <div className="mt-4">
            <ErrorBanner error={saveOnboardingMutation.error} />
          </div>
        ) : null}

        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="onb-inst" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
              Institution
            </label>
            <input
              id="onb-inst"
              type="text"
              value={institution}
              onChange={(e) => setInstitution(e.target.value)}
              placeholder="e.g., Bengaluru School of Management"
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="onb-exp" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
              Experience Level
            </label>
            <select
              id="onb-exp"
              value={experienceLevel}
              onChange={(e) =>
                setExperienceLevel(e.target.value as 'beginner' | 'intermediate' | 'advanced')
              }
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
            >
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </div>
          <div>
            <label htmlFor="onb-goals" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
              Primary Learning Goal
            </label>
            <input
              id="onb-goals"
              type="text"
              value={learningGoals}
              onChange={(e) => setLearningGoals(e.target.value)}
              placeholder="e.g., Master unit economics and marketing ROI"
              className="mt-1 w-full rounded-xl border px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="mt-4 flex justify-end">
          <GlowButton
            type="button"
            variant="ghost"
            disabled={saveOnboardingMutation.isPending}
            onClick={() => {
              setSavedNotice(null);
              saveOnboardingMutation.mutate();
            }}
            className="text-xs"
          >
            {saveOnboardingMutation.isPending ? 'Saving...' : 'Save onboarding preferences'}
          </GlowButton>
        </div>
      </GlassPanel>

      {/* Step 2: Learning Journey Selection */}
      <section className="space-y-3">
        <div>
          <h2 className="text-lg font-semibold text-[#F5F7FF]">2. Select Your Learning Journey</h2>
          <p className="text-xs text-[#9BA9C2]">
            All three journeys remain accessible inside every QuickBite session.
          </p>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          {journeys.map((journey: LearningJourney) => {
            const active = selectedJourney === journey.slug;
            return (
              <button
                key={journey.slug}
                type="button"
                onClick={() => setSelectedJourney(journey.slug)}
                className={`flex flex-col justify-between rounded-2xl border p-5 text-left transition-all ${
                  active
                    ? 'border-[#8B7CFF] bg-[#8B7CFF]/15 ring-2 ring-[#8B7CFF]/35'
                    : 'border-white/10 bg-[#111A2E]/75 hover:border-white/25'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-base font-bold text-[#F5F7FF]">{journey.title}</span>
                    {active ? <Badge variant="indigo">Selected</Badge> : null}
                  </div>
                  <p className="mt-1 text-xs font-medium text-[#37D6C0]">{journey.tagline}</p>
                  <p className="mt-2.5 text-sm text-[#9BA9C2]">{journey.description}</p>
                </div>
                <div className="mt-4 border-t border-white/10 pt-3 text-xs text-[#9BA9C2]/80">
                  Missions: {journey.mission_codes.join(', ')}
                </div>
              </button>
            );
          })}
        </div>
      </section>

      {/* Step 3: Startup Scenario Discovery */}
      <section className="space-y-3">
        <div>
          <h2 className="text-lg font-semibold text-[#F5F7FF]">3. Choose a Startup Scenario</h2>
          <p className="text-xs text-[#9BA9C2]">
            Start a brand-new independent session with real PostgreSQL state initialization.
          </p>
        </div>

        {createSessionMutation.error ? <ErrorBanner error={createSessionMutation.error} /> : null}

        <div className="grid gap-4 md:grid-cols-2">
          {scenarios.map((scenario) => (
            <GlassPanel key={scenario.id} elevated className="flex flex-col justify-between p-6">
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge variant="emerald">{scenario.industry}</Badge>
                  <span className="text-xs font-medium text-[#9BA9C2]">
                    {scenario.city} · {scenario.total_turns} turns · {formatLabel(scenario.difficulty_level)}
                  </span>
                </div>
                <h3 className="mt-3 text-xl font-bold text-[#F5F7FF]">{scenario.title}</h3>
                {scenario.subtitle ? (
                  <p className="mt-1 text-sm text-[#9BA9C2]">{scenario.subtitle}</p>
                ) : null}
                <div className="mt-4 flex flex-wrap gap-2 text-xs">
                  <Badge variant="teal">Starting Capital: {formatINR(scenario.initial_capital)}</Badge>
                  <Badge variant="slate">Currency: {scenario.currency_code}</Badge>
                </div>
              </div>

              <div className="mt-6">
                <GlowButton
                  type="button"
                  disabled={createSessionMutation.isPending}
                  onClick={() => createSessionMutation.mutate(scenario.slug)}
                  className="w-full"
                >
                  <Rocket className="h-4 w-4" />
                  <span>
                    {createSessionMutation.isPending
                      ? 'Initializing QuickBite...'
                      : `Start New ${scenario.title} Session`}
                  </span>
                </GlowButton>
              </div>
            </GlassPanel>
          ))}
        </div>
      </section>

      {/* Step 4: Resume Existing Sessions */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-[#F5F7FF]">Your Simulation Sessions</h2>
            <p className="text-xs text-[#9BA9C2]">
              Resume any active run or inspect results from completed runs.
            </p>
          </div>
          {sessions.length >= 2 ? (
            <GlowButton
              type="button"
              variant="secondary"
              onClick={() => navigate('/compare')}
              className="px-3 py-1.5 text-xs"
            >
              <Sparkles className="h-3.5 w-3.5" />
              <span>Compare Sessions</span>
            </GlowButton>
          ) : null}
        </div>

        {resumeSessionMutation.error ? <ErrorBanner error={resumeSessionMutation.error} /> : null}

        {sessions.length === 0 ? (
          <EmptyState
            title="No simulation sessions yet"
            description="Start your first QuickBite Bengaluru session above to begin with ₹5,00,000 in starting capital."
          />
        ) : (
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {sessions.map((s) => (
              <GlassPanel key={s.id} className="flex flex-col justify-between p-4">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-bold text-[#F5F7FF]">
                      Session #{s.session_number}
                    </span>
                    <Badge variant={s.status === 'completed' ? 'emerald' : 'indigo'}>
                      {formatLabel(s.status)}
                    </Badge>
                  </div>
                  <p className="mt-1 text-xs text-[#9BA9C2]">
                    Turn {s.current_turn} · Started {formatDateTime(s.started_at)}
                  </p>
                </div>
                <div className="mt-4">
                  {s.status === 'completed' ? (
                    <GlowButton
                      type="button"
                      variant="ghost"
                      onClick={() => navigate(`/sessions/${s.id}/results`)}
                      className="w-full py-1.5 text-xs"
                    >
                      <span>View Results</span>
                      <ArrowRight className="h-3.5 w-3.5" />
                    </GlowButton>
                  ) : (
                    <GlowButton
                      type="button"
                      variant="primary"
                      disabled={resumeSessionMutation.isPending}
                      onClick={() => resumeSessionMutation.mutate(s.id)}
                      className="w-full py-1.5 text-xs"
                    >
                      <Play className="h-3.5 w-3.5" />
                      <span>Resume Session</span>
                    </GlowButton>
                  )}
                </div>
              </GlassPanel>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
