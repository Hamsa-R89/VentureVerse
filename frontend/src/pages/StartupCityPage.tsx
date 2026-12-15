import { useCallback, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ArrowDown,
  ArrowLeft,
  ArrowRight,
  ArrowUp,
  Building2,
  Compass,
  Gamepad2,
  Globe2,
  Lock,
  Moon,
  Palette,
  Pause,
  Play,
  Sparkles,
  Sun,
  Trophy,
  Unlock,
} from 'lucide-react';
import { gameApi, type HQTheme, type WorldBuildingState } from '../api/game';
import { StartupCityCanvas } from '../game/startupCity/StartupCityCanvas';
import { CITY_BOUND, StartupCityController, type CityPlayerState } from '../game/startupCity/cityEngine';
import { Badge, ErrorBanner, GlassPanel, GlowButton, LoadingBlock } from '../components/ui/Primitives';
import { formatINR } from '../lib/format';

export function StartupCityPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [dayMode, setDayMode] = useState(false);
  const [paused, setPaused] = useState(false);
  const [showHqCustomizer, setShowHqCustomizer] = useState(false);
  const [hqError, setHqError] = useState<unknown>(null);

  const worldQuery = useQuery({
    queryKey: ['game-world-state'],
    queryFn: gameApi.getWorldState,
  });

  const buildings = worldQuery.data?.buildings ?? [];
  const controllerRef = useRef<StartupCityController>(new StartupCityController(buildings));
  const virtualInputRef = useRef<{ forward: number; right: number; sprint: boolean }>({
    forward: 0,
    right: 0,
    sprint: false,
  });
  const [player, setPlayer] = useState<CityPlayerState>(() => ({ ...controllerRef.current.player }));

  const hqMutation = useMutation({
    mutationFn: gameApi.customizeHq,
    onSuccess: async () => {
      setHqError(null);
      await queryClient.invalidateQueries({ queryKey: ['game-world-state'] });
    },
    onError: (err) => setHqError(err),
  });

  const handleInteract = useCallback(
    (b: WorldBuildingState) => {
      if (!b.unlocked) return;
      navigate(b.route);
    },
    [navigate],
  );

  const handleTogglePause = useCallback(() => {
    setPaused((v) => !v);
  }, []);

  if (worldQuery.isLoading) {
    return <LoadingBlock label="Entering Full 3D Startup City..." />;
  }

  if (worldQuery.error || !worldQuery.data) {
    return <ErrorBanner error={worldQuery.error} onRetry={() => void worldQuery.refetch()} />;
  }

  const world = worldQuery.data;
  const nearbyBuilding = world.buildings.find((b) => b.id === player.nearbyBuildingId) ?? null;

  return (
    <div className="mx-auto max-w-[1480px] space-y-4">
      {/* Top Game World HUD Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <Badge variant="emerald">
            <Compass className="h-3.5 w-3.5" />
            <span>Full 3D Startup City · Open World</span>
          </Badge>
          <span className="vv-gold-badge rounded-full px-3 py-0.5 text-xs font-bold">
            Lvl {world.level} {world.level_title} · {world.xp}/{world.xp_for_next_level} XP
          </span>
          <span className="rounded-full border border-[#39E6D0]/35 bg-[#073B3A]/92 px-2.5 py-0.5 text-xs font-medium text-[#FFFFFF]">
            HQ Tier {world.hq_tier} · {world.unlocked_districts.length}/6 Districts Unlocked
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setDayMode((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#39E6D0]/35 bg-[#073B3A]/92 px-3 py-1.5 text-xs font-semibold text-[#FFFFFF] hover:bg-[#087F80]"
          >
            {dayMode ? <Moon className="h-3.5 w-3.5 text-[#39E6D0]" /> : <Sun className="h-3.5 w-3.5 text-[#39E6D0]" />}
            <span>{dayMode ? 'Night City' : 'Day City'}</span>
          </button>

          <button
            type="button"
            onClick={() => setShowHqCustomizer((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#39E6D0]/50 bg-[#0B5552] px-3 py-1.5 text-xs font-semibold text-[#FFFFFF] hover:bg-[#087F80]/25"
          >
            <Palette className="h-3.5 w-3.5" />
            <span>Customize HQ</span>
          </button>

          <Link to="/play/startup-rush">
            <GlowButton className="py-1.5 text-xs">
              <Gamepad2 className="h-3.5 w-3.5" />
              <span>Play Challenges</span>
            </GlowButton>
          </Link>

          <Link to="/universe">
            <GlowButton variant="secondary" className="py-1.5 text-xs">
              <Globe2 className="h-3.5 w-3.5" />
              <span>Miniature 3D World</span>
            </GlowButton>
          </Link>
        </div>
      </div>

      {/* HQ Theme & Expansion Drawer (Synced to PostgreSQL -> Updates Both Full 3D & Miniature Worlds!) */}
      {showHqCustomizer ? (
        <GlassPanel elevated className="flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
          <div className="space-y-1">
            <p className="text-xs font-bold text-[#172C2B]">
              Customize {world.active_startup_name} Headquarters (Tier {world.hq_tier} / 5)
            </p>
            <p className="text-[11px] text-[#6F8582]">
              Changes persist in PostgreSQL and instantly update both the Full 3D Startup City and the Miniature 3D World.
            </p>
            {hqError ? <ErrorBanner error={hqError} /> : null}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {(['emerald', 'cyan', 'violet', 'gold'] as HQTheme[]).map((theme) => (
              <button
                key={theme}
                type="button"
                disabled={hqMutation.isPending}
                onClick={() => hqMutation.mutate({ hq_theme: theme })}
                className={`rounded-lg border px-3 py-1.5 text-xs font-semibold capitalize transition ${
                  world.hq_theme === theme
                    ? 'border-[#087F80] bg-[#087F80] text-[#FFFFFF]'
                    : 'border-[#C9E4DE] bg-[#FFFFFF] text-[#172C2B] hover:border-[#12B8AE] hover:bg-[#DDF8F2]'
                }`}
              >
                {theme}
              </button>
            ))}

            <GlowButton
              type="button"
              disabled={hqMutation.isPending || world.hq_tier >= 5}
              onClick={() => hqMutation.mutate({ upgrade_hq_tier: true })}
              className="text-xs"
            >
              <Sparkles className="h-3.5 w-3.5" />
              <span>
                {world.hq_tier >= 5
                  ? 'Max HQ Tier 5'
                  : `Expand HQ -> Tier ${world.hq_tier + 1} (Req Lvl ${world.hq_tier + 1})`}
              </span>
            </GlowButton>
          </div>
        </GlassPanel>
      ) : null}

      {/* Full-Screen 3D Explorable City Viewport */}
      <div className="relative h-[72vh] min-h-[540px] w-full overflow-hidden rounded-3xl border border-[#39E6D0]/30 bg-[#080E1F] shadow-2xl">
        <StartupCityCanvas
          buildings={world.buildings}
          hqTier={world.hq_tier}
          hqTheme={world.hq_theme}
          dayMode={dayMode}
          paused={paused}
          virtualInputRef={virtualInputRef}
          controllerRef={controllerRef}
          onPlayerUpdate={setPlayer}
          onInteractBuilding={handleInteract}
          onTogglePause={handleTogglePause}
        />

        {/* Top-Left Startup Telemetry HUD */}
        <div className="pointer-events-none absolute left-4 top-4 space-y-2">
          <div className="rounded-2xl border border-[#39E6D0]/40 bg-[#073B3A]/92 px-4 py-2.5 backdrop-blur-md">
            <p className="text-[10px] font-bold uppercase tracking-wider text-[#39E6D0]">
              {world.active_startup_name} ({world.active_industry_code.toUpperCase()})
            </p>
            <p className="mt-0.5 text-sm font-extrabold text-[#FFFFFF]">
              {world.active_cash_balance ? formatINR(world.active_cash_balance) : '₹5,00,000.00'} · Turn{' '}
              {world.active_turn_number ?? 1}
            </p>
          </div>
        </div>

        {/* Top-Right Live 2D Mini-Map */}
        <div className="pointer-events-none absolute right-4 top-4 rounded-2xl border border-[#39E6D0]/40 bg-[#073B3A]/92 p-2.5 backdrop-blur-md">
          <p className="mb-1 text-center text-[9px] font-bold uppercase tracking-wider text-[#DDF8F2]">
            City Mini-Map
          </p>
          <div className="relative h-28 w-28 overflow-hidden rounded-xl border border-[#39E6D0]/35 bg-[#073B3A]/92">
            {world.buildings.map((b) => {
              const leftPct = ((b.position[0] + CITY_BOUND) / (CITY_BOUND * 2)) * 100;
              const topPct = ((b.position[2] + CITY_BOUND) / (CITY_BOUND * 2)) * 100;
              return (
                <span
                  key={b.id}
                  style={{
                    left: `${leftPct}%`,
                    top: `${topPct}%`,
                    backgroundColor: b.unlocked ? b.color : '#475569',
                  }}
                  className="absolute h-2 w-2 -translate-x-1/2 -translate-y-1/2 rounded-sm"
                />
              );
            })}
            {/* Live Player Dot */}
            <span
              style={{
                left: `${((player.x + CITY_BOUND) / (CITY_BOUND * 2)) * 100}%`,
                top: `${((player.z + CITY_BOUND) / (CITY_BOUND * 2)) * 100}%`,
              }}
              className="absolute h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white ring-2 ring-[#39E6D0]/50"
            />
          </div>
        </div>

        {/* Dynamic Proximity Building Interaction Prompt */}
        {nearbyBuilding ? (
          <div className="absolute inset-x-0 bottom-20 flex justify-center px-4">
            <GlassPanel elevated className="flex max-w-lg flex-wrap items-center justify-between gap-4 rounded-2xl border-[#12B8AE]/50 p-4">
              <div className="space-y-0.5">
                <div className="flex items-center gap-2">
                  <Building2 className="h-4 w-4 text-[#087F80]" />
                  <span className="text-sm font-bold text-[#172C2B]">{nearbyBuilding.name}</span>
                  {nearbyBuilding.unlocked ? (
                    <Badge variant="emerald">
                      <Unlock className="h-3 w-3" />
                      <span>Unlocked</span>
                    </Badge>
                  ) : (
                    <Badge variant="amber">
                      <Lock className="h-3 w-3" />
                      <span>Locked</span>
                    </Badge>
                  )}
                </div>
                <p className="text-xs text-[#6F8582]">
                  {nearbyBuilding.unlocked ? nearbyBuilding.description : nearbyBuilding.unlock_requirement}
                </p>
              </div>

              {nearbyBuilding.unlocked ? (
                <div className="flex gap-2">
                  <GlowButton type="button" onClick={() => navigate(nearbyBuilding.route)} className="text-xs">
                    <span>[E] Enter {nearbyBuilding.department}</span>
                  </GlowButton>
                  {nearbyBuilding.challenge_mode ? (
                    <Link
                      to={`/play/startup-rush?mode=${nearbyBuilding.challenge_mode}&env=${nearbyBuilding.district}`}
                    >
                      <GlowButton variant="secondary" className="text-xs">
                        <Gamepad2 className="h-3.5 w-3.5" />
                        <span>Play Challenge</span>
                      </GlowButton>
                    </Link>
                  ) : null}
                </div>
              ) : null}
            </GlassPanel>
          </div>
        ) : null}

        {/* Bottom Controls Bar + Touch D-Pad */}
        <div className="absolute inset-x-4 bottom-4 flex items-end justify-between gap-3">
          {/* Touch/Click D-Pad for mobile/mouse accessibility */}
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              aria-label="Walk Left"
              onPointerDown={() => { virtualInputRef.current.right = -1; }}
              onPointerUp={() => { virtualInputRef.current.right = 0; }}
              onPointerLeave={() => { virtualInputRef.current.right = 0; }}
              className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#39E6D0]/40 bg-[#073B3A]/92 text-[#FFFFFF]"
            >
              <ArrowLeft className="h-4 w-4" />
            </button>
            <div className="flex flex-col gap-1.5">
              <button
                type="button"
                aria-label="Walk Forward"
                onPointerDown={() => { virtualInputRef.current.forward = 1; }}
                onPointerUp={() => { virtualInputRef.current.forward = 0; }}
                onPointerLeave={() => { virtualInputRef.current.forward = 0; }}
                className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#39E6D0]/40 bg-[#073B3A]/92 text-[#FFFFFF]"
              >
                <ArrowUp className="h-4 w-4" />
              </button>
              <button
                type="button"
                aria-label="Walk Backward"
                onPointerDown={() => { virtualInputRef.current.forward = -1; }}
                onPointerUp={() => { virtualInputRef.current.forward = 0; }}
                onPointerLeave={() => { virtualInputRef.current.forward = 0; }}
                className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#39E6D0]/40 bg-[#073B3A]/92 text-[#FFFFFF]"
              >
                <ArrowDown className="h-4 w-4" />
              </button>
            </div>
            <button
              type="button"
              aria-label="Walk Right"
              onPointerDown={() => { virtualInputRef.current.right = 1; }}
              onPointerUp={() => { virtualInputRef.current.right = 0; }}
              onPointerLeave={() => { virtualInputRef.current.right = 0; }}
              className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#39E6D0]/40 bg-[#073B3A]/92 text-[#FFFFFF]"
            >
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>

          <div className="hidden rounded-xl border border-[#39E6D0]/35 bg-[#073B3A]/92 px-3.5 py-2 text-[11px] text-[#DDF8F2] backdrop-blur-md md:block">
            <strong className="text-[#FFFFFF]">WASD / Arrows</strong>: Walk ·{' '}
            <strong className="text-[#FFFFFF]">Shift</strong>: Run ·{' '}
            <strong className="text-[#FFFFFF]">Space</strong>: Jump ·{' '}
            <strong className="text-[#FFFFFF]">Mouse Drag</strong>: Rotate Camera ·{' '}
            <strong className="text-[#39E6D0]">E</strong>: Enter Building ·{' '}
            <strong className="text-[#FFFFFF]">Esc</strong>: Pause
          </div>

          <button
            type="button"
            onClick={() => setPaused((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#39E6D0]/40 bg-[#073B3A]/92 px-3 py-2 text-xs font-semibold text-[#FFFFFF]"
          >
            {paused ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
            <span>{paused ? 'Resume' : 'Pause'}</span>
          </button>
        </div>

        {/* Pause Menu Overlay */}
        {paused ? (
          <div className="absolute inset-0 flex items-center justify-center bg-[#073B3A]/75 p-4 backdrop-blur-sm">
            <GlassPanel elevated className="max-w-sm space-y-4 rounded-3xl p-6 text-center">
              <Trophy className="mx-auto h-7 w-7 text-[#087F80]" />
              <h2 className="text-xl font-bold text-[#172C2B]">Startup City Paused</h2>
              <p className="text-xs font-medium text-[#6F8582]">
                Level {world.level} {world.level_title} · {world.achievements.length} Achievements
              </p>
              <div className="flex flex-col gap-2">
                <GlowButton type="button" onClick={() => setPaused(false)} className="justify-center">
                  <span>Resume Exploration</span>
                </GlowButton>
                <Link to="/play/startup-rush">
                  <GlowButton variant="secondary" className="w-full justify-center">
                    <span>Play 3D Challenges</span>
                  </GlowButton>
                </Link>
                <Link to="/universe">
                  <GlowButton variant="secondary" className="w-full justify-center">
                    <span>Switch to Miniature 3D World</span>
                  </GlowButton>
                </Link>
              </div>
            </GlassPanel>
          </div>
        ) : null}
      </div>
    </div>
  );
}
