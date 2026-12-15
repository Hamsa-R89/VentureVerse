import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ArrowDown,
  ArrowLeft,
  ArrowRight,
  ArrowUp,
  Award,
  CheckCircle2,
  Flame,
  Gamepad2,
  Globe2,
  Heart,
  Lock,
  Pause,
  Play,
  RotateCcw,
  Shield,
  Sparkles,
  Timer,
  Trophy,
  Volume2,
  VolumeX,
} from 'lucide-react';
import {
  gameApi,
  type ChallengeMode,
  type EnvironmentCode,
  type GameRunSubmitResponse,
} from '../api/game';
import { sessionApi } from '../api/services';
import { StartupRushEngine } from '../game/startupRush/engine';
import { StartupRushCanvas } from '../game/startupRush/StartupRushCanvas';
import { CHALLENGE_MODES, RUSH_ENVIRONMENTS } from '../game/startupRush/catalog';
import { soundEngine } from '../game/audio/soundEngine';
import type { RushHudSnapshot, RushRunResult } from '../game/startupRush/types';
import { Badge, GlassPanel, GlowButton } from '../components/ui/Primitives';
import { formatINR, makeIdempotencyKey } from '../lib/format';

export function StartupRushPage() {
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();

  const initialMode = (searchParams.get('mode') as ChallengeMode | null) || 'startup_rush';
  const validInitialMode: ChallengeMode = initialMode in CHALLENGE_MODES ? initialMode : 'startup_rush';
  const initialEnv =
    (searchParams.get('env') as EnvironmentCode | null) ||
    CHALLENGE_MODES[validInitialMode].defaultEnvironment;
  const validInitialEnv: EnvironmentCode = initialEnv in RUSH_ENVIRONMENTS ? initialEnv : 'startup_city';

  const [challengeMode, setChallengeMode] = useState<ChallengeMode>(validInitialMode);
  const [environmentCode, setEnvironmentCode] = useState<EnvironmentCode>(validInitialEnv);
  const [graphicsQuality, setGraphicsQuality] = useState<'high' | 'medium' | 'low'>('high');
  const [muted, setMuted] = useState(false);
  const [fps, setFps] = useState<number>(60);
  const [selectedSessionId, setSelectedSessionId] = useState<string>('');

  const worldQuery = useQuery({
    queryKey: ['game-world-state'],
    queryFn: gameApi.getWorldState,
  });

  const sessionsQuery = useQuery({
    queryKey: ['sessions'],
    queryFn: () => sessionApi.list(),
  });

  const leaderboardQuery = useQuery({
    queryKey: ['game-leaderboard', 'cohort'],
    queryFn: () => gameApi.getLeaderboard('cohort'),
  });

  const world = worldQuery.data;
  const sessions = sessionsQuery.data ?? [];
  const defaultSession = sessions.find((s) => s.status !== 'completed') ?? sessions[0] ?? null;
  const activeSession = sessions.find((s) => s.id === selectedSessionId) ?? defaultSession;

  const unlockedDistricts = new Set<EnvironmentCode>(
    world?.unlocked_districts ?? ['startup_city', 'retail_restaurant'],
  );

  const engineRef = useRef<StartupRushEngine>(
    new StartupRushEngine({
      startupName: activeSession?.startup_name || 'QuickBite Bengaluru',
      sessionId: activeSession?.id ?? null,
      challengeMode: validInitialMode,
      environmentCode: validInitialEnv,
    }),
  );

  const [hud, setHud] = useState<RushHudSnapshot>(() => engineRef.current.getHudSnapshot());
  const [result, setResult] = useState<RushRunResult | null>(null);
  const [serverOutcome, setServerOutcome] = useState<GameRunSubmitResponse | null>(null);

  useEffect(() => {
    soundEngine.setMuted(muted);
  }, [muted]);

  const submitRunMutation = useMutation({
    mutationFn: (run: RushRunResult) =>
      gameApi.submitRun({
        idempotency_key: makeIdempotencyKey('rush'),
        challenge_mode: engineRef.current.state.challengeMode,
        environment_code: engineRef.current.state.environmentCode,
        session_id: run.sessionId,
        score: run.score,
        distance_meters: run.distanceMeters,
        customers_collected: run.customersCollected,
        investors_collected: run.investorsCollected,
        funding_raised_inr: run.fundingRaisedInr,
        obstacles_hit: run.obstaclesHit,
        survived: run.survivedFullSprint,
        objectives_completed: run.objectivesCompleted,
        achievements_unlocked: run.achievements,
        events_triggered: run.eventsTriggered,
        learning_feedback: run.learningFeedback,
      }),
    onSuccess: async (res) => {
      setServerOutcome(res);
      if (res.leveled_up || res.newly_unlocked_achievements.length > 0) {
        soundEngine.play('achievement');
      }
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['game-world-state'] }),
        queryClient.invalidateQueries({ queryKey: ['game-leaderboard'] }),
        queryClient.invalidateQueries({ queryKey: ['learner-progress'] }),
      ]);
    },
  });

  const submitMutateRef = useRef(submitRunMutation.mutate);
  submitMutateRef.current = submitRunMutation.mutate;

  const handleRunFinished = useCallback((runResult: RushRunResult) => {
    setResult(runResult);
    setServerOutcome(null);
    submitMutateRef.current(runResult);
  }, []);

  const handleStartNewRun = (overrideMode?: ChallengeMode, overrideEnv?: EnvironmentCode) => {
    const modeToUse = overrideMode ?? challengeMode;
    const envToUse = overrideEnv ?? environmentCode;
    setChallengeMode(modeToUse);
    setEnvironmentCode(envToUse);
    setResult(null);
    setServerOutcome(null);
    engineRef.current.reset(
      activeSession?.startup_name || world?.active_startup_name || 'QuickBite Bengaluru',
      activeSession?.id ?? world?.active_session_id ?? null,
      undefined,
      modeToUse,
      envToUse,
    );
    engineRef.current.start();
    setHud(engineRef.current.getHudSnapshot());
  };

  const modeCfg = CHALLENGE_MODES[challengeMode];
  const envCfg = RUSH_ENVIRONMENTS[environmentCode];

  return (
    <div className="mx-auto max-w-[1440px] space-y-4">
      {/* Top Game Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <Badge variant="teal">
            <Gamepad2 className="h-3.5 w-3.5" />
            <span>{modeCfg.name} · {envCfg.name}</span>
          </Badge>
          {world ? (
            <span className="vv-gold-badge rounded-full px-2.5 py-0.5 text-[11px] font-bold">
              Lvl {world.level} {world.level_title} · {world.xp} XP · Best: {world.best_score.toLocaleString()}
            </span>
          ) : null}
          <span className="rounded-lg border border-[#C9E4DE] bg-[#FFFFFF] px-2 py-0.5 text-[10px] font-mono font-semibold text-[#172C2B]">
            {fps} FPS
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            aria-label={muted ? 'Unmute game audio' : 'Mute game audio'}
            onClick={() => setMuted((v) => !v)}
            className="inline-flex items-center gap-1 rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-2.5 py-1.5 text-xs font-medium text-[#172C2B] hover:border-[#12B8AE] hover:bg-[#DDF8F2]"
          >
            {muted ? <VolumeX className="h-3.5 w-3.5 text-[#6F8582]" /> : <Volume2 className="h-3.5 w-3.5 text-[#087F80]" />}
            <span>{muted ? 'Muted' : 'SFX On'}</span>
          </button>

          <select
            aria-label="Graphics Quality"
            value={graphicsQuality}
            onChange={(e) => setGraphicsQuality(e.target.value as 'high' | 'medium' | 'low')}
            className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-2.5 py-1.5 text-xs font-medium text-[#172C2B]"
          >
            <option value="high">Graphics: High</option>
            <option value="medium">Graphics: Medium</option>
            <option value="low">Graphics: Low</option>
          </select>

          {hud.phase === 'playing' || hud.phase === 'paused' ? (
            <button
              type="button"
              onClick={() => {
                engineRef.current.togglePause();
                setHud(engineRef.current.getHudSnapshot());
              }}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#087F80] bg-[#087F80] px-3 py-1.5 text-xs font-semibold text-[#FFFFFF] hover:bg-[#0B5552]"
            >
              {hud.phase === 'paused' ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
              <span>{hud.phase === 'paused' ? 'Resume (P)' : 'Pause (P)'}</span>
            </button>
          ) : null}

          <Link
            to="/play/city"
            className="inline-flex items-center gap-1 rounded-xl border border-[#12B8AE]/50 bg-[#DDF8F2] px-3 py-1.5 text-xs font-semibold text-[#073B3A] hover:bg-[#C9F2EA]"
          >
            <Globe2 className="h-3.5 w-3.5 text-[#087F80]" />
            <span>3D Startup City</span>
          </Link>
        </div>
      </div>

      {/* Full-Screen 3D Game Stage */}
      <div className="relative h-[70vh] min-h-[540px] w-full overflow-hidden rounded-3xl border border-[#12B8AE]/35 bg-[#073B3A] shadow-2xl">
        <StartupRushCanvas
          engineRef={engineRef}
          environmentCode={environmentCode}
          graphicsQuality={graphicsQuality}
          onHudUpdate={setHud}
          onRunFinished={handleRunFinished}
          onFpsUpdate={setFps}
        />

        {/* Top Live Arcade HUD */}
        <div className="pointer-events-none absolute inset-x-4 top-4 flex flex-wrap items-start justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <div className="rounded-2xl border border-[#12B8AE]/45 bg-[#073B3A]/90 px-4 py-2 backdrop-blur-md">
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#DDF8F2]">Score</p>
              <p className="text-xl font-extrabold text-[#FFFFFF]">{hud.score.toLocaleString()}</p>
            </div>
            <div className="rounded-2xl border border-[#12B8AE]/45 bg-[#073B3A]/90 px-3.5 py-2 backdrop-blur-md">
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#DDF8F2]">Combo</p>
              <p className="flex items-center gap-1 text-base font-extrabold text-[#39E6D0]">
                <Flame className="h-4 w-4" />
                <span>{hud.multiplier}x</span>
              </p>
            </div>
            <div className="rounded-2xl border border-[#12B8AE]/45 bg-[#073B3A]/90 px-3.5 py-2 backdrop-blur-md">
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#DDF8F2]">Runway Lives</p>
              <div className="mt-0.5 flex items-center gap-1">
                {Array.from({ length: hud.maxLives }).map((_, i) => (
                  <Heart
                    key={i}
                    className={`h-4 w-4 ${i < hud.lives ? 'fill-[#FF647C] text-[#FF647C]' : 'text-[#FFFFFF]/25'}`}
                  />
                ))}
                {hud.hasShield ? <Shield className="ml-1 h-4 w-4 text-[#39E6D0]" /> : null}
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="rounded-2xl border border-[#12B8AE]/45 bg-[#073B3A]/90 px-3.5 py-2 backdrop-blur-md">
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#DDF8F2]">Time Left</p>
              <p className="flex items-center gap-1 text-lg font-extrabold text-[#39E6D0]">
                <Timer className="h-4 w-4" />
                <span>{hud.timeRemainingSec}s</span>
              </p>
            </div>
            <div className="rounded-2xl border border-[#12B8AE]/45 bg-[#073B3A]/90 px-3.5 py-2 backdrop-blur-md">
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#DDF8F2]">Acquired</p>
              <p className="text-sm font-bold text-[#39E6D0]">
                {hud.customersCollected} Cust · {formatINR(hud.fundingRaisedInr)}
              </p>
            </div>
          </div>
        </div>

        {/* Live Objectives Tracker */}
        {hud.phase === 'playing' ? (
          <div className="pointer-events-none absolute right-4 top-24 hidden w-60 space-y-1.5 rounded-2xl border border-[#12B8AE]/45 bg-[#073B3A]/90 p-3 backdrop-blur-md md:block">
            <p className="text-[10px] font-bold uppercase tracking-wider text-[#39E6D0]">Sprint Objectives</p>
            {hud.objectives.map((obj) => (
              <div key={obj.id} className="flex items-center justify-between gap-2 text-[11px]">
                <span className={obj.completed ? 'text-[#39E6D0] line-through' : 'text-[#DDF8F2]'}>
                  {obj.label}
                </span>
                {obj.completed ? <CheckCircle2 className="h-3.5 w-3.5 text-[#39E6D0]" /> : null}
              </div>
            ))}
          </div>
        ) : null}

        {/* Live Event & Action Feedback Banner */}
        {hud.phase === 'playing' && hud.bannerText ? (
          <div className="pointer-events-none absolute inset-x-0 top-20 flex justify-center px-4">
            <div
              className={`rounded-full border px-4 py-1.5 text-xs font-bold shadow-lg backdrop-blur-md ${
                hud.bannerTone === 'critical'
                  ? 'border-[#FF647C]/60 bg-[#073B3A]/90 text-[#FFE4E6]'
                  : hud.bannerTone === 'warning'
                    ? 'border-[#39E6D0]/60 bg-[#073B3A]/90 text-[#FEF3C7]'
                    : 'border-[#39E6D0]/60 bg-[#073B3A]/90 text-[#DDF8F2]'
              }`}
            >
              {hud.bannerText}
            </div>
          </div>
        ) : null}

        {/* On-Screen Touch / Click Controls */}
        {hud.phase === 'playing' ? (
          <div className="absolute inset-x-4 bottom-4 flex items-center justify-between">
            <div className="flex gap-2">
              <button
                type="button"
                aria-label="Move Left"
                onClick={() => engineRef.current.moveLeft()}
                className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[#12B8AE]/50 bg-[#073B3A]/90 text-[#FFFFFF] backdrop-blur-md active:scale-95"
              >
                <ArrowLeft className="h-5 w-5" />
              </button>
              <button
                type="button"
                aria-label="Move Right"
                onClick={() => engineRef.current.moveRight()}
                className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[#12B8AE]/50 bg-[#073B3A]/90 text-[#FFFFFF] backdrop-blur-md active:scale-95"
              >
                <ArrowRight className="h-5 w-5" />
              </button>
            </div>

            <div className="hidden rounded-xl border border-[#12B8AE]/45 bg-[#073B3A]/90 px-3 py-1.5 text-[11px] text-[#DDF8F2] backdrop-blur-md sm:block">
              <strong className="text-[#FFFFFF]">A / D</strong>: Lanes ·{' '}
              <strong className="text-[#FFFFFF]">W / Space</strong>: Jump ·{' '}
              <strong className="text-[#FFFFFF]">S / Down</strong>: Slide ·{' '}
              <strong className="text-[#FFFFFF]">P</strong>: Pause
            </div>

            <div className="flex gap-2">
              <button
                type="button"
                aria-label="Slide"
                onClick={() => engineRef.current.slide()}
                className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[#12B8AE]/50 bg-[#073B3A]/90 text-[#DDF8F2] backdrop-blur-md active:scale-95"
              >
                <ArrowDown className="h-5 w-5" />
              </button>
              <button
                type="button"
                aria-label="Jump"
                onClick={() => engineRef.current.jump()}
                className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[#12B8AE]/50 bg-[#073B3A]/90 text-[#39E6D0] backdrop-blur-md active:scale-95"
              >
                <ArrowUp className="h-5 w-5" />
              </button>
            </div>
          </div>
        ) : null}

        {/* Pre-Run Challenge & District Selector Overlay */}
        {hud.phase === 'ready' ? (
          <div className="absolute inset-0 flex items-center justify-center overflow-y-auto bg-[#073B3A]/75 p-4 backdrop-blur-sm">
            <GlassPanel elevated className="my-auto w-full max-w-3xl space-y-4 rounded-3xl p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <Badge variant="teal">
                    <Sparkles className="h-3.5 w-3.5" />
                    <span>8 Entrepreneurship Challenges · 6 3D Districts</span>
                  </Badge>
                  <h1 className="mt-1.5 text-2xl font-extrabold text-[#172C2B]">{modeCfg.name}</h1>
                  <p className="text-xs text-[#6F8582]">{modeCfg.tagline}</p>
                </div>

                {world?.daily_challenge ? (
                  <button
                    type="button"
                    onClick={() =>
                      handleStartNewRun(
                        world.daily_challenge.challenge_mode,
                        world.daily_challenge.environment_code,
                      )
                    }
                    className="rounded-2xl border border-[#12B8AE]/55 bg-[#DDF8F2] px-3.5 py-2 text-left transition hover:bg-[#C9F2EA]"
                  >
                    <p className="text-[10px] font-bold uppercase text-[#087F80]">
                      {world.daily_challenge.completed_today ? 'Daily Completed ✓' : `Daily Bonus +${world.daily_challenge.bonus_xp} XP`}
                    </p>
                    <p className="text-xs font-bold text-[#073B3A]">{world.daily_challenge.title}</p>
                  </button>
                ) : null}
              </div>

              {/* 8 Challenge Mode Selector */}
              <div>
                <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-[#087F80]">
                  1. Select Playable Challenge
                </p>
                <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
                  {Object.values(CHALLENGE_MODES).map((m) => {
                    const isSelected = challengeMode === m.mode;
                    return (
                      <button
                        key={m.mode}
                        type="button"
                        onClick={() => {
                          setChallengeMode(m.mode);
                          if (unlockedDistricts.has(m.defaultEnvironment)) {
                            setEnvironmentCode(m.defaultEnvironment);
                          }
                        }}
                        className={`rounded-xl border p-2.5 text-left text-xs transition ${
                          isSelected
                            ? 'border-[#087F80] bg-[#087F80] text-[#FFFFFF] shadow-sm'
                            : 'border-[#C9E4DE] bg-[#FFFFFF] text-[#172C2B] hover:border-[#12B8AE] hover:bg-[#F3FAF8]'
                        }`}
                      >
                        <p className={`font-bold ${isSelected ? 'text-[#FFFFFF]' : 'text-[#172C2B]'}`}>{m.name}</p>
                        <p className={`mt-0.5 text-[10px] ${isSelected ? 'text-[#DDF8F2]' : 'text-[#6F8582]'}`}>
                          {m.durationSec}s · {m.lives} Lives
                        </p>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* 6 3D Environments Selector */}
              <div>
                <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-[#087F80]">
                  2. Select 3D District Environment
                </p>
                <div className="grid gap-2 sm:grid-cols-3">
                  {Object.values(RUSH_ENVIRONMENTS).map((env) => {
                    const unlocked = unlockedDistricts.has(env.code);
                    const isSelected = environmentCode === env.code;
                    return (
                      <button
                        key={env.code}
                        type="button"
                        disabled={!unlocked}
                        onClick={() => setEnvironmentCode(env.code)}
                        className={`rounded-xl border p-2.5 text-left text-xs transition ${
                          !unlocked
                            ? 'cursor-not-allowed border-[#C9E4DE] bg-[#F3FAF8] text-[#6F8582]'
                            : isSelected
                              ? 'border-[#087F80] bg-[#087F80] text-[#FFFFFF] shadow-sm'
                              : 'border-[#C9E4DE] bg-[#FFFFFF] text-[#172C2B] hover:border-[#12B8AE] hover:bg-[#F3FAF8]'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-1">
                          <span className={`font-bold ${!unlocked ? 'text-[#172C2B]/75' : isSelected ? 'text-[#FFFFFF]' : 'text-[#172C2B]'}`}>
                            {env.name}
                          </span>
                          {!unlocked ? <Lock className="h-3 w-3 text-[#087F80]" /> : null}
                        </div>
                        <p className={`mt-0.5 text-[10px] ${!unlocked ? 'text-[#6F8582]' : isSelected ? 'text-[#DDF8F2]' : 'text-[#6F8582]'}`}>
                          {unlocked ? `${env.difficultyMultiplier}x speed · ${env.propType}` : `Unlocks at Level ${env.unlockLevel}`}
                        </p>
                      </button>
                    );
                  })}
                </div>
              </div>

              {sessions.length > 0 ? (
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <select
                    aria-label="Link Run to Active Startup"
                    value={activeSession?.id ?? ''}
                    onChange={(e) => setSelectedSessionId(e.target.value)}
                    className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs font-medium text-[#172C2B]"
                  >
                    {sessions.map((s) => (
                      <option key={s.id} value={s.id}>
                        Linked Startup: {s.startup_name || 'QuickBite Bengaluru'} (Turn {s.current_turn})
                      </option>
                    ))}
                  </select>

                  <GlowButton type="button" onClick={() => handleStartNewRun()} className="px-6 py-2.5 text-sm">
                    <Play className="h-4 w-4" />
                    <span>Start {modeCfg.durationSec}s {modeCfg.name}</span>
                  </GlowButton>
                </div>
              ) : (
                <GlowButton type="button" onClick={() => handleStartNewRun()} className="w-full justify-center py-3 text-sm">
                  <Play className="h-4 w-4" />
                  <span>Start {modeCfg.durationSec}s {modeCfg.name}</span>
                </GlowButton>
              )}
            </GlassPanel>
          </div>
        ) : null}

        {/* Pause Overlay */}
        {hud.phase === 'paused' ? (
          <div className="absolute inset-0 flex items-center justify-center bg-[#073B3A]/75 p-4 backdrop-blur-sm">
            <GlassPanel elevated className="max-w-sm space-y-4 rounded-3xl p-6 text-center">
              <h2 className="text-2xl font-bold text-[#172C2B]">Game Paused</h2>
              <div className="flex justify-center gap-3">
                <GlowButton
                  type="button"
                  onClick={() => {
                    engineRef.current.togglePause();
                    setHud(engineRef.current.getHudSnapshot());
                  }}
                >
                  <Play className="h-4 w-4" />
                  <span>Resume</span>
                </GlowButton>
                <GlowButton type="button" variant="secondary" onClick={() => handleStartNewRun()}>
                  <RotateCcw className="h-4 w-4" />
                  <span>Restart</span>
                </GlowButton>
              </div>
            </GlassPanel>
          </div>
        ) : null}

        {/* Results, Server XP & Controlled Business Simulation Action Overlay */}
        {hud.phase === 'finished' && result ? (
          <div className="absolute inset-0 flex items-center justify-center overflow-y-auto bg-[#073B3A]/75 p-4 backdrop-blur-md">
            <GlassPanel elevated className="my-auto w-full max-w-2xl space-y-4 rounded-3xl p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <Badge variant={result.survivedFullSprint ? 'emerald' : 'amber'}>
                  <Trophy className="h-3.5 w-3.5" />
                  <span>{result.survivedFullSprint ? 'Challenge Complete!' : 'Runway Exhausted'}</span>
                </Badge>
                {serverOutcome ? (
                  <span className="vv-gold-badge rounded-full px-3 py-0.5 text-xs font-bold">
                    +{serverOutcome.xp_awarded} XP Persisted in PostgreSQL
                    {serverOutcome.leveled_up ? ` · LEVEL UP -> Lvl ${serverOutcome.new_level}!` : ''}
                  </span>
                ) : (
                  <span className="text-xs font-medium text-[#6F8582]">Saving to PostgreSQL...</span>
                )}
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl border border-[#C9E4DE] bg-[#F3FAF8] p-3 text-center">
                  <p className="text-[10px] font-semibold uppercase text-[#6F8582]">Score</p>
                  <p className="mt-0.5 text-lg font-extrabold text-[#087F80]">{result.score.toLocaleString()}</p>
                </div>
                <div className="rounded-xl border border-[#C9E4DE] bg-[#F3FAF8] p-3 text-center">
                  <p className="text-[10px] font-semibold uppercase text-[#6F8582]">Customers</p>
                  <p className="mt-0.5 text-lg font-extrabold text-[#087F80]">{result.customersCollected}</p>
                </div>
                <div className="rounded-xl border border-[#C9E4DE] bg-[#F3FAF8] p-3 text-center">
                  <p className="text-[10px] font-semibold uppercase text-[#6F8582]">Value Raised</p>
                  <p className="mt-0.5 text-sm font-extrabold text-[#087F80]">{formatINR(result.fundingRaisedInr)}</p>
                </div>
                <div className="rounded-xl border border-[#C9E4DE] bg-[#F3FAF8] p-3 text-center">
                  <p className="text-[10px] font-semibold uppercase text-[#6F8582]">Objectives</p>
                  <p className="mt-0.5 text-lg font-extrabold text-[#172C2B]">
                    {result.objectivesCompleted}/{result.totalObjectives}
                  </p>
                </div>
              </div>

              {serverOutcome?.newly_unlocked_districts.length ? (
                <div className="rounded-xl border border-[#12B8AE]/45 bg-[#DDF8F2] p-3 text-xs font-semibold text-[#073B3A]">
                  New 3D District(s) Unlocked (Synced to Startup City &amp; Miniature World):{' '}
                  {serverOutcome.newly_unlocked_districts.join(', ')}
                </div>
              ) : null}

              {result.achievements.length > 0 ? (
                <div className="flex flex-wrap items-center gap-2">
                  <Award className="h-4 w-4 text-[#087F80]" />
                  {result.achievements.map((a) => (
                    <span key={a} className="vv-gold-badge rounded-full px-2.5 py-0.5 text-[11px] font-bold">
                      {a}
                    </span>
                  ))}
                </div>
              ) : null}

              {/* Controlled Integration with Real Business Simulation */}
              {serverOutcome?.recommended_simulation_action ? (
                <div className="rounded-2xl border border-[#C9E4DE] bg-[#F3FAF8] p-4 text-xs">
                  <p className="font-bold text-[#073B3A]">
                    Business Concept: {serverOutcome.recommended_simulation_action.concept}
                  </p>
                  <p className="mt-1 text-[#172C2B]">
                    {serverOutcome.recommended_simulation_action.explanation}
                  </p>
                  <p className="mt-1.5 text-[11px] text-[#6F8582]">
                    Game scores award XP &amp; unlock districts — actual startup cash only changes when you confirm a real decision in the deterministic simulation engine.
                  </p>
                  <Link
                    to={serverOutcome.recommended_simulation_action.target_route}
                    className="mt-2.5 inline-block"
                  >
                    <GlowButton variant="secondary" className="text-xs">
                      <span>{serverOutcome.recommended_simulation_action.action_label}</span>
                    </GlowButton>
                  </Link>
                </div>
              ) : null}

              <div className="rounded-2xl border border-[#C9E4DE] bg-[#F3FAF8] p-3.5 text-xs text-[#172C2B] space-y-1">
                <p className="font-bold text-[#087F80]">Run Feedback</p>
                {result.learningFeedback.map((fb, idx) => (
                  <p key={idx}>• {fb}</p>
                ))}
              </div>

              <div className="flex flex-wrap justify-end gap-2">
                <Link to="/play/city">
                  <GlowButton variant="secondary">
                    <Globe2 className="h-4 w-4" />
                    <span>Explore 3D City</span>
                  </GlowButton>
                </Link>
                <GlowButton type="button" onClick={() => handleStartNewRun()}>
                  <RotateCcw className="h-4 w-4" />
                  <span>Play Again</span>
                </GlowButton>
              </div>
            </GlassPanel>
          </div>
        ) : null}
      </div>

      {/* Real Cohort / Personal Leaderboard Strip (Zero Fake Players) */}
      {leaderboardQuery.data ? (
        <GlassPanel className="flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-[#087F80]">
              Real PostgreSQL Leaderboard ({leaderboardQuery.data.scope})
            </p>
            <p className="text-[11px] text-[#6F8582]">{leaderboardQuery.data.note}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            {leaderboardQuery.data.entries.slice(0, 5).map((entry) => (
              <div
                key={`${entry.rank}-${entry.display_name}`}
                className={`rounded-xl border px-3 py-1.5 text-xs ${
                  entry.is_current_user
                    ? 'border-[#087F80] bg-[#DDF8F2] text-[#073B3A]'
                    : 'border-[#C9E4DE] bg-[#FFFFFF] text-[#172C2B]'
                }`}
              >
                <span className="font-bold text-[#087F80]">#{entry.rank}</span> {entry.display_name} ·{' '}
                <strong>{entry.best_score.toLocaleString()}</strong> pts (Lvl {entry.level})
              </div>
            ))}
          </div>
        </GlassPanel>
      ) : null}
    </div>
  );
}
