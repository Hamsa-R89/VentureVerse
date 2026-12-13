import { useMemo } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowRight, Globe2, Lock, Sparkles, Unlock } from 'lucide-react';
import { learnerApi, sessionApi } from '../api/services';
import { IsometricScene, type SceneBuilding } from '../components/3d/IsometricScene';
import { Badge, ErrorBanner, GlassPanel, GlowButton, LoadingBlock } from '../components/ui/Primitives';

interface UniverseWorld {
  id: string;
  name: string;
  department: string;
  description: string;
  unlocked: boolean;
  unlockRequirement: string;
  route: string;
  color: string;
  position: [number, number, number];
  size: [number, number, number];
}

export function StartupUniversePage() {
  const navigate = useNavigate();

  const sessionsQuery = useQuery({
    queryKey: ['sessions'],
    queryFn: () => sessionApi.list(),
  });

  const progressQuery = useQuery({
    queryKey: ['learner-progress'],
    queryFn: () => learnerApi.getProgress(),
  });

  const sessions = sessionsQuery.data ?? [];
  const activeSession = sessions.find((s) => s.status !== 'completed') ?? sessions[0] ?? null;
  const maxTurn = sessions.reduce((acc, s) => Math.max(acc, s.current_turn), 0);
  const sid = activeSession?.id ?? null;

  const worlds: UniverseWorld[] = useMemo(
    () => [
      {
        id: 'hq',
        name: activeSession?.startup_name || 'QuickBite Starter World',
        department: 'Starter Island · Operations & Strategy',
        description: 'Begin your adventure here: inspect capital, understand departments, and launch Turn 1.',
        unlocked: true,
        unlockRequirement: 'Always unlocked',
        route: sid ? `/sessions/${sid}/hub` : '/tutorial',
        color: '#8B7CFF',
        position: [0, 0, 0],
        size: [2.2, 3.0, 2.2],
      },
      {
        id: 'finance',
        name: 'Finance Citadel',
        department: 'Finance',
        description: 'Master cash flow, fixed vs. variable expenses, burn rate, and break-even economics.',
        unlocked: Boolean(sid),
        unlockRequirement: 'Launch QuickBite Tutorial or your own startup first.',
        route: sid ? `/sessions/${sid}/finance` : '/choose-journey',
        color: '#39D9A5',
        position: [3.2, 0, -1.6],
        size: [1.8, 2.2, 1.8],
      },
      {
        id: 'marketing',
        name: 'Marketing Arena Island',
        department: 'Marketing',
        description: 'Plan ₹1,00,000 segmented campaigns, optimize CAC, and measure Marketing ROI.',
        unlocked: Boolean(sid),
        unlockRequirement: 'Launch a startup session first.',
        route: sid ? `/sessions/${sid}/marketing-arena` : '/choose-journey',
        color: '#37D6C0',
        position: [-3.4, 0, -1.6],
        size: [1.8, 2.1, 1.8],
      },
      {
        id: 'operations',
        name: 'Operations & Decision Core',
        department: 'Operations',
        description: 'Balance customer demand with fleet/service capacity and execute simulation turns.',
        unlocked: Boolean(sid),
        unlockRequirement: 'Launch a startup session first.',
        route: sid ? `/sessions/${sid}/decision-arena` : '/choose-journey',
        color: '#F6B94B',
        position: [-3.2, 0, 2.4],
        size: [1.9, 1.9, 1.9],
      },
      {
        id: 'hr',
        name: 'HR & People Center',
        department: 'Human Resources',
        description: 'Manage team capacity, employee productivity, and organizational morale.',
        unlocked: Boolean(sid),
        unlockRequirement: 'Launch a startup session first.',
        route: sid ? `/sessions/${sid}/decision-arena` : '/choose-journey',
        color: '#F472B6',
        position: [3.6, 0, 1.8],
        size: [1.7, 2.0, 1.7],
      },
      {
        id: 'boardroom',
        name: 'Executive Boardroom',
        department: 'Boardroom Crisis',
        description: 'Step into the miniature glass boardroom to resolve metric-triggered crises with 5 executives.',
        unlocked: Boolean(sid) && maxTurn >= 2,
        unlockRequirement: 'Complete Turn 1 in Decision Arena to unlock Boardroom Crisis.',
        route: sid ? `/sessions/${sid}/boardroom-crisis` : '/choose-journey',
        color: '#FF647C',
        position: [2.2, 0, 3.8],
        size: [1.8, 1.6, 1.5],
      },
      {
        id: 'strategy',
        name: 'Strategy Studio',
        department: 'Strategy & Concept Graph',
        description: 'Map business concept dependencies and author SWOT & Business Model Canvas frameworks.',
        unlocked: Boolean(sid),
        unlockRequirement: 'Launch a startup session first.',
        route: sid ? `/sessions/${sid}/connect-the-dots` : '/choose-journey',
        color: '#A78BFA',
        position: [-2.2, 0, 3.8],
        size: [1.7, 1.7, 1.5],
      },
      {
        id: 'technology',
        name: 'Technology & AI Lab',
        department: 'Technology & AI Mentors',
        description: 'Consult Professor Nova, Strategy Sage, and 6 grounded specialist AI advisors.',
        unlocked: Boolean(sid),
        unlockRequirement: 'Launch a startup session first.',
        route: sid ? `/sessions/${sid}/personas` : '/choose-journey',
        color: '#8B7CFF',
        position: [0, 0, -3.7],
        size: [2.0, 2.6, 1.7],
      },
      {
        id: 'analytics',
        name: 'Analytics Observatory',
        department: 'Business Analytics',
        description: 'Inspect long-term concept mastery, rubric trends, and replay comparisons.',
        unlocked: true,
        unlockRequirement: 'Always unlocked',
        route: '/progress',
        color: '#60A5FA',
        position: [3.8, 0, -4.1],
        size: [1.5, 2.2, 1.5],
      },
      {
        id: 'workspace',
        name: 'Employee Workspace',
        department: 'Missions & Reflections',
        description: 'Review verified mission objectives, team tasks, and founder learning reflections.',
        unlocked: Boolean(sid),
        unlockRequirement: 'Launch a startup session first.',
        route: sid ? `/sessions/${sid}/missions` : '/tutorial',
        color: '#38BDF8',
        position: [-3.8, 0, -4.1],
        size: [1.6, 1.6, 1.5],
      },
    ],
    [activeSession, maxTurn, sid],
  );

  if (sessionsQuery.isLoading || progressQuery.isLoading) {
    return <LoadingBlock label="Rendering 3D Startup Universe..." />;
  }

  if (sessionsQuery.error || progressQuery.error) {
    return <ErrorBanner error={sessionsQuery.error || progressQuery.error} />;
  }

  const sceneBuildings: SceneBuilding[] = worlds.map((w) => ({
    id: w.id,
    name: w.name,
    department: w.department,
    subtitle: w.unlocked ? w.description : `Locked: ${w.unlockRequirement}`,
    metricLabel: 'Status',
    metricValue: w.unlocked ? 'Unlocked' : 'Locked',
    color: w.unlocked ? w.color : '#475569',
    status: w.unlocked ? 'healthy' : 'warning',
    position: w.position,
    size: w.size,
    route: w.route,
    unlocked: w.unlocked,
  }));

  function handleSelect(b: SceneBuilding) {
    const target = worlds.find((w) => w.id === b.id);
    if (!target || !target.unlocked) return;
    navigate(target.route);
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-col justify-between gap-4 border-b border-white/10 pb-5 sm:flex-row sm:items-end">
        <div>
          <Badge variant="indigo">
            <Globe2 className="h-3.5 w-3.5" />
            <span>Interactive 3D Business Universe</span>
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-[#F5F7FF] sm:text-3xl">Explore Startup Worlds</h1>
          <p className="mt-1 text-sm text-[#9BA9C2]">
            Click any glowing unlocked island in the 3D scene—or use the accessible 2D world map below—to enter that
            business domain.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/choose-journey">
            <GlowButton variant="secondary">
              <Sparkles className="h-4 w-4" />
              <span>Choose Journey</span>
            </GlowButton>
          </Link>
          <Link to={sid ? `/sessions/${sid}/missions` : '/tutorial'}>
            <GlowButton>
              <span>{sid ? 'Continue Active Mission' : 'Start QuickBite Tutorial'}</span>
              <ArrowRight className="h-4 w-4" />
            </GlowButton>
          </Link>
        </div>
      </div>

      {/* Interactive Realistic 3D Miniature Startup Campus (10 Buildings) */}
      <GlassPanel elevated className="overflow-hidden rounded-3xl p-4">
        <IsometricScene
          buildings={sceneBuildings}
          industryCode={activeSession?.industry_code || 'foodtech'}
          title={`${activeSession?.startup_name || 'VentureVerse'} — 10-Building Miniature Startup Campus`}
          onSelectBuilding={handleSelect}
          height={410}
        />
      </GlassPanel>

      {/* Accessible 2D World Navigation Cards (Keyboard & Screen-Reader Friendly) */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {worlds.map((w) => (
          <GlassPanel
            key={w.id}
            className={`flex flex-col justify-between rounded-2xl p-5 ${
              w.unlocked ? 'vv-quest-card' : 'opacity-70'
            }`}
          >
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-bold uppercase tracking-wider text-[#37D6C0]">{w.department}</span>
                {w.unlocked ? (
                  <Badge variant="emerald">
                    <Unlock className="h-3 w-3" />
                    <span>Unlocked</span>
                  </Badge>
                ) : (
                  <Badge variant="slate">
                    <Lock className="h-3 w-3" />
                    <span>Locked</span>
                  </Badge>
                )}
              </div>
              <h2 className="mt-2 text-base font-bold text-[#F5F7FF]">{w.name}</h2>
              <p className="mt-1 text-xs text-[#9BA9C2]">{w.description}</p>
              {!w.unlocked ? (
                <p className="mt-2 rounded-lg bg-[#F6B94B]/10 px-2.5 py-1.5 text-[11px] text-[#FDE68A]">
                  Unlock requirement: {w.unlockRequirement}
                </p>
              ) : null}
            </div>

            <div className="mt-4 pt-3 border-t border-white/10">
              {w.unlocked ? (
                <Link to={w.route} className="block">
                  <GlowButton variant="secondary" className="w-full justify-center">
                    <span>Enter World</span>
                    <ArrowRight className="h-4 w-4" />
                  </GlowButton>
                </Link>
              ) : (
                <button
                  type="button"
                  disabled
                  className="w-full cursor-not-allowed rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-xs font-medium text-[#9BA9C2]"
                >
                  Complete Prerequisite First
                </button>
              )}
            </div>
          </GlassPanel>
        ))}
      </div>
    </div>
  );
}
