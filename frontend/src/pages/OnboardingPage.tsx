import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowRight, CheckCircle2, Compass, Play, Rocket, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { learnerApi, scenarioApi, sessionApi } from '../api/services';
import { Badge, Card, EmptyState, ErrorBanner, LoadingBlock, SuccessBanner } from '../components/ui/Primitives';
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
      <div className="flex flex-col justify-between gap-4 border-b border-slate-200 pb-6 sm:flex-row sm:items-end">
        <div>
          <Badge variant="indigo">
            <Compass className="h-3.5 w-3.5" />
            <span>Learner Onboarding & Scenario Hub</span>
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-slate-900 sm:text-3xl">
            Welcome, {user?.full_name}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Configure your profile, choose a learning journey, and launch or resume your QuickBite Bengaluru startup simulation.
          </p>
        </div>
      </div>

      {/* Step 1: Learner Profile Setup */}
      <Card className="p-6">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">1. Learner Setup</h2>
            <p className="text-sm text-slate-600">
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
            <label htmlFor="onb-inst" className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Institution
            </label>
            <input
              id="onb-inst"
              type="text"
              value={institution}
              onChange={(e) => setInstitution(e.target.value)}
              placeholder="e.g., Bengaluru School of Management"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="onb-exp" className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Experience Level
            </label>
            <select
              id="onb-exp"
              value={experienceLevel}
              onChange={(e) =>
                setExperienceLevel(e.target.value as 'beginner' | 'intermediate' | 'advanced')
              }
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </div>
          <div>
            <label htmlFor="onb-goals" className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Primary Learning Goal
            </label>
            <input
              id="onb-goals"
              type="text"
              value={learningGoals}
              onChange={(e) => setLearningGoals(e.target.value)}
              placeholder="e.g., Master unit economics and marketing ROI"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="mt-4 flex justify-end">
          <button
            type="button"
            disabled={saveOnboardingMutation.isPending}
            onClick={() => {
              setSavedNotice(null);
              saveOnboardingMutation.mutate();
            }}
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50 disabled:opacity-60"
          >
            {saveOnboardingMutation.isPending ? 'Saving...' : 'Save onboarding preferences'}
          </button>
        </div>
      </Card>

      {/* Step 2: Official Learning Journey Selection */}
      <section className="space-y-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">2. Select Your Learning Journey</h2>
          <p className="text-sm text-slate-600">
            Choose your starting focus — all three journeys remain accessible inside every QuickBite session.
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
                className={`flex flex-col justify-between rounded-xl border p-5 text-left transition-all ${
                  active
                    ? 'border-indigo-600 bg-indigo-50/40 ring-2 ring-indigo-600/20'
                    : 'border-slate-200 bg-white hover:border-slate-300'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-base font-bold text-slate-900">{journey.title}</span>
                    {active ? <Badge variant="indigo">Selected</Badge> : null}
                  </div>
                  <p className="mt-1 text-xs font-medium text-indigo-700">{journey.tagline}</p>
                  <p className="mt-2.5 text-sm text-slate-600">{journey.description}</p>
                </div>
                <div className="mt-4 border-t border-slate-200/80 pt-3 text-xs text-slate-500">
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
          <h2 className="text-lg font-semibold text-slate-900">3. Choose a Startup Scenario</h2>
          <p className="text-sm text-slate-600">
            Start a brand-new independent session with real PostgreSQL state initialization.
          </p>
        </div>

        {createSessionMutation.error ? <ErrorBanner error={createSessionMutation.error} /> : null}

        <div className="grid gap-4 md:grid-cols-2">
          {scenarios.map((scenario) => (
            <Card key={scenario.id} className="flex flex-col justify-between p-6">
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge variant="emerald">{scenario.industry}</Badge>
                  <span className="text-xs font-medium text-slate-500">
                    {scenario.city} · {scenario.total_turns} turns · {formatLabel(scenario.difficulty_level)}
                  </span>
                </div>
                <h3 className="mt-3 text-xl font-bold text-slate-900">{scenario.title}</h3>
                {scenario.subtitle ? (
                  <p className="mt-1 text-sm text-slate-600">{scenario.subtitle}</p>
                ) : null}
                <div className="mt-4 flex flex-wrap gap-3 text-xs">
                  <span className="rounded-lg bg-slate-100 px-3 py-1.5 font-semibold text-slate-800">
                    Starting Capital: {formatINR(scenario.initial_capital)}
                  </span>
                  <span className="rounded-lg bg-slate-100 px-3 py-1.5 font-medium text-slate-700">
                    Currency: {scenario.currency_code}
                  </span>
                </div>
              </div>

              <div className="mt-6">
                <button
                  type="button"
                  disabled={createSessionMutation.isPending}
                  onClick={() => createSessionMutation.mutate(scenario.slug)}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
                >
                  <Rocket className="h-4 w-4" />
                  <span>
                    {createSessionMutation.isPending
                      ? 'Initializing QuickBite...'
                      : `Start New ${scenario.title} Session`}
                  </span>
                </button>
              </div>
            </Card>
          ))}
        </div>
      </section>

      {/* Step 4: Resume Existing Sessions */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Your Simulation Sessions</h2>
            <p className="text-sm text-slate-600">
              Resume any active run or inspect results from completed runs.
            </p>
          </div>
          {sessions.length >= 2 ? (
            <button
              type="button"
              onClick={() => navigate('/compare')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
            >
              <Sparkles className="h-3.5 w-3.5 text-indigo-600" />
              <span>Compare Sessions</span>
            </button>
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
              <Card key={s.id} className="flex flex-col justify-between p-4">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-bold text-slate-900">
                      Session #{s.session_number}
                    </span>
                    <Badge variant={s.status === 'completed' ? 'emerald' : 'indigo'}>
                      {formatLabel(s.status)}
                    </Badge>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Turn {s.current_turn} · Started {formatDateTime(s.started_at)}
                  </p>
                </div>
                <div className="mt-4 flex gap-2">
                  {s.status === 'completed' ? (
                    <button
                      type="button"
                      onClick={() => navigate(`/sessions/${s.id}/results`)}
                      className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
                    >
                      <span>View Results</span>
                      <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                  ) : (
                    <button
                      type="button"
                      disabled={resumeSessionMutation.isPending}
                      onClick={() => resumeSessionMutation.mutate(s.id)}
                      className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
                    >
                      <Play className="h-3.5 w-3.5" />
                      <span>Resume Session</span>
                    </button>
                  )}
                </div>
              </Card>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
