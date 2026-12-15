import React, { useState } from 'react';
import { Link, NavLink, useNavigate, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  AlertTriangle,
  BarChart3,
  BookOpen,
  Building2,
  Compass,
  EyeOff,
  Flag,
  Gamepad2,
  GitCompare,
  Globe2,
  GraduationCap,
  Layers,
  LayoutDashboard,
  LogOut,
  Megaphone,
  Menu,
  MessageSquare,
  Network,
  PanelLeftClose,
  PanelLeftOpen,
  Rocket,
  Sliders,
  Sparkles,
  Trophy,
  UserCircle,
  Users,
  Wallet,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useAccessibility } from '../../context/AccessibilityContext';
import { learnerApi, sessionApi } from '../../api/services';
import { computePlayerProgression } from '../../lib/guidedJourney';
import { formatINR, formatLabel } from '../../lib/format';

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, profile, logout } = useAuth();
  const { reducedMotion, disable3D, toggleReducedMotion, toggleDisable3D } = useAccessibility();
  const { sessionId } = useParams<{ sessionId?: string }>();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);

  const sessionQuery = useQuery({
    queryKey: ['session', sessionId],
    queryFn: () => sessionApi.get(sessionId!),
    enabled: Boolean(sessionId),
    staleTime: 10_000,
  });

  const hudProgressQuery = useQuery({
    queryKey: ['learner-progress'],
    queryFn: () => learnerApi.getProgress(),
    staleTime: 30_000,
  });

  const hudSessionsQuery = useQuery({
    queryKey: ['sessions'],
    queryFn: () => sessionApi.list(),
    staleTime: 30_000,
  });

  const hudProgression = computePlayerProgression(hudProgressQuery.data, hudSessionsQuery.data ?? []);

  const selectedJourney =
    typeof profile?.metadata_json?.selected_journey === 'string'
      ? formatLabel(profile.metadata_json.selected_journey)
      : 'All Journeys';

  const sessionNav: NavItem[] = sessionId
    ? [
        { to: `/sessions/${sessionId}/hub`, label: 'Startup Hub 3D', icon: LayoutDashboard },
        { to: `/sessions/${sessionId}/missions`, label: 'Mission Map', icon: Flag },
        { to: `/sessions/${sessionId}/connect-the-dots`, label: 'Concept Connector', icon: Network },
        { to: `/sessions/${sessionId}/decision-arena`, label: 'Decision Arena', icon: Sliders },
        { to: `/sessions/${sessionId}/marketing-arena`, label: 'Marketing Arena', icon: Megaphone },
        { to: `/sessions/${sessionId}/finance`, label: 'Finance Control', icon: Wallet },
        { to: `/sessions/${sessionId}/boardroom-crisis`, label: 'Boardroom Crisis', icon: AlertTriangle },
        { to: `/sessions/${sessionId}/mentor`, label: 'Business Mentor AI', icon: MessageSquare },
        { to: `/sessions/${sessionId}/personas`, label: 'AI Mentor Hall', icon: Sparkles },
        { to: `/sessions/${sessionId}/advisors`, label: '6 Specialist Advisors', icon: Layers },
        { to: `/sessions/${sessionId}/frameworks`, label: 'Frameworks', icon: Layers },
        { to: `/sessions/${sessionId}/reflections`, label: 'Reflections & Eval', icon: BookOpen },
        { to: `/sessions/${sessionId}/results`, label: 'Results & Replay', icon: Trophy },
      ]
    : [];

  const isEducatorOrAdmin = user?.role === 'educator' || user?.role === 'admin';

  const globalNav: NavItem[] = [
    { to: '/play/hq', label: '3D Company HQ', icon: Building2 },
    { to: '/universe', label: 'Miniature 3D HQ', icon: Globe2 },
    { to: '/play/city', label: '3D Startup City', icon: Compass },
    { to: '/play/startup-rush', label: 'Play Startup Rush', icon: Gamepad2 },
    { to: '/dashboard', label: 'Overview', icon: Sparkles },
    { to: '/choose-journey', label: 'Choose Journey', icon: Compass },
    { to: '/journey', label: 'Progress Journey', icon: Trophy },
    { to: '/startups', label: 'My Startups', icon: Rocket },
    { to: '/tutorial', label: 'QuickBite Tutorial', icon: BookOpen },
    { to: '/startup-studio', label: 'Startup Idea Studio', icon: Layers },
    { to: '/onboarding', label: 'Learning Journeys', icon: Compass },
    { to: '/startup-setup', label: 'Startup Setup', icon: Rocket },
    { to: '/progress', label: 'Learning Analytics', icon: BarChart3 },
    { to: '/compare', label: 'Compare Sessions', icon: GitCompare },
    ...(isEducatorOrAdmin ? [{ to: '/educator', label: 'Educator Dashboard', icon: GraduationCap }] : []),
    { to: '/classrooms', label: 'Classrooms', icon: Users },
    { to: '/profile', label: 'Profile & Settings', icon: UserCircle },
  ];

  async function handleLogout() {
    await logout();
    navigate('/login');
  }

  const state = sessionQuery.data?.business_state;

  const renderLinks = (items: NavItem[]) =>
    items.map(({ to, label, icon: Icon }) => (
      <NavLink
        key={to}
        to={to}
        onClick={() => setMobileOpen(false)}
        title={collapsed ? label : undefined}
        className={({ isActive }) =>
          `flex items-center gap-2.5 rounded-xl px-3 py-2 text-xs font-medium transition-all ${
            isActive
              ? 'bg-[#087F80]/85 text-[#FFFFFF] ring-1 ring-[#39E6D0]/60 shadow-sm'
              : 'text-[#DDF8F2]/85 hover:bg-[#0B5552] hover:text-[#FFFFFF]'
          }`
        }
      >
        <Icon className="h-4 w-4 shrink-0 text-[#39E6D0]" />
        {!collapsed ? <span className="truncate">{label}</span> : null}
      </NavLink>
    ));

  return (
    <div className="vv-ambient-bg min-h-screen overflow-x-hidden text-[#172C2B]">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b border-[#0B5552] bg-gradient-to-r from-[#073B3A] via-[#0B5552] to-[#073B3A] text-[#FFFFFF] shadow-sm backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-[1520px] items-center justify-between px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label="Toggle mobile navigation"
              onClick={() => setMobileOpen((v) => !v)}
              className="rounded-lg p-1.5 text-[#DDF8F2] hover:bg-white/10 lg:hidden"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <Link to="/dashboard" className="flex items-center gap-2 font-bold text-[#FFFFFF]">
              <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-[#12B8AE] to-[#39E6D0] text-xs font-extrabold text-[#073B3A] shadow-sm">
                VV
              </span>
              <span className="text-base tracking-tight text-[#FFFFFF]">VentureVerse</span>
            </Link>

            <div className="hidden items-center gap-2 border-l border-[#12B8AE]/30 pl-3 text-xs md:flex">
              <Link
                to="/journey"
                className="vv-gold-badge inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-bold"
                title="View Progress Journey & Badges"
              >
                <Trophy className="h-3 w-3 text-[#39E6D0]" />
                <span>
                  Lvl {hudProgression.level} · {hudProgression.xp} XP
                </span>
              </Link>
              <span className="rounded-full bg-[#087F80]/45 px-2.5 py-0.5 font-medium text-[#DDF8F2] ring-1 ring-[#39E6D0]/35">
                {selectedJourney}
              </span>
              {sessionQuery.data ? (
                <>
                  <span className="font-semibold text-[#FFFFFF]">
                    {sessionQuery.data.startup_name || 'QuickBite'} #{sessionQuery.data.session_number}
                  </span>
                  <span className="rounded-full bg-[#0B5552] px-2 py-0.5 text-[#DDF8F2] ring-1 ring-[#12B8AE]/35">
                    Turn {sessionQuery.data.current_turn}
                  </span>
                  {state ? (
                    <span className="rounded-full bg-[#12B8AE]/25 px-2.5 py-0.5 font-semibold text-[#39E6D0] tabular-nums ring-1 ring-[#39E6D0]/45">
                      {formatINR(state.cash_balance)}
                    </span>
                  ) : null}
                </>
              ) : null}
            </div>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            <button
              type="button"
              onClick={toggleDisable3D}
              title="Toggle 3D WebGL scenes for performance or accessibility"
              className={`hidden items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-medium transition-colors sm:inline-flex ${
                disable3D
                  ? 'border-[#39E6D0]/60 bg-[#087F80]/55 text-[#FFFFFF]'
                  : 'border-[#12B8AE]/35 bg-[#0B5552]/70 text-[#DDF8F2] hover:text-[#FFFFFF]'
              }`}
            >
              <EyeOff className="h-3 w-3" />
              <span>{disable3D ? '3D Off' : '3D On'}</span>
            </button>

            <button
              type="button"
              onClick={toggleReducedMotion}
              title="Toggle reduced motion"
              className={`hidden rounded-lg border px-2.5 py-1 text-[11px] font-medium transition-colors md:inline-flex ${
                reducedMotion
                  ? 'border-[#39E6D0]/60 bg-[#087F80]/55 text-[#FFFFFF]'
                  : 'border-[#12B8AE]/35 bg-[#0B5552]/70 text-[#DDF8F2] hover:text-[#FFFFFF]'
              }`}
            >
              {reducedMotion ? 'Motion Reduced' : 'Motion Full'}
            </button>

            <Link to="/profile" className="hidden text-right text-xs hover:opacity-90 sm:block">
              <p className="font-semibold text-[#FFFFFF]">{user?.full_name}</p>
              <p className="text-[#DDF8F2]/80">{user?.email}</p>
            </Link>

            <button
              type="button"
              onClick={() => void handleLogout()}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#12B8AE]/40 bg-[#0B5552] px-3 py-1.5 text-xs font-semibold text-[#FFFFFF] hover:bg-[#087F80]"
            >
              <LogOut className="h-3.5 w-3.5 text-[#39E6D0]" />
              <span className="hidden sm:inline">Sign out</span>
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto flex max-w-[1520px]">
        {/* Collapsible Desktop Sidebar */}
        <aside
          className={`hidden shrink-0 border-r border-[#0B5552] bg-gradient-to-b from-[#073B3A] to-[#0B5552] text-[#FFFFFF] transition-all lg:block ${
            collapsed ? 'w-20' : 'w-64'
          }`}
        >
          <div className="sticky top-14 flex h-[calc(100vh-3.5rem)] flex-col justify-between overflow-y-auto p-3">
            <nav aria-label="Primary navigation" className="space-y-5">
              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={() => setCollapsed((v) => !v)}
                  aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
                  className="rounded-lg p-1.5 text-[#DDF8F2] hover:bg-[#087F80]/50 hover:text-[#FFFFFF]"
                >
                  {collapsed ? (
                    <PanelLeftOpen className="h-4 w-4" />
                  ) : (
                    <PanelLeftClose className="h-4 w-4" />
                  )}
                </button>
              </div>

              {sessionNav.length > 0 ? (
                <div>
                  {!collapsed ? (
                    <p className="px-3 text-[10px] font-bold uppercase tracking-widest text-[#39E6D0]">
                      Active QuickBite Session
                    </p>
                  ) : null}
                  <div className="mt-2 space-y-1">{renderLinks(sessionNav)}</div>
                </div>
              ) : null}

              <div>
                {!collapsed ? (
                  <p className="px-3 text-[10px] font-bold uppercase tracking-widest text-[#DDF8F2]/65">
                    Platform
                  </p>
                ) : null}
                <div className="mt-2 space-y-1">{renderLinks(globalNav)}</div>
              </div>
            </nav>

            {!collapsed ? (
              <div className="rounded-xl border border-[#12B8AE]/30 bg-[#073B3A]/75 p-3 text-[11px] text-[#DDF8F2]/85">
                Deterministic PostgreSQL simulation · Live Gemini AI mentoring.
              </div>
            ) : null}
          </div>
        </aside>

        {/* Mobile Drawer */}
        {mobileOpen ? (
          <div className="fixed inset-0 z-40 flex lg:hidden">
            <div className="fixed inset-0 bg-[#073B3A]/70 backdrop-blur-xs" onClick={() => setMobileOpen(false)} />
            <div className="relative z-50 flex w-72 flex-col border-r border-[#0B5552] bg-gradient-to-b from-[#073B3A] to-[#0B5552] p-4 text-[#FFFFFF] shadow-2xl">
              <div className="mb-4 flex items-center justify-between">
                <span className="font-bold text-[#FFFFFF]">VentureVerse Navigation</span>
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg p-1 text-[#DDF8F2] hover:bg-white/10"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              <nav className="space-y-5 overflow-y-auto">
                {sessionNav.length > 0 ? (
                  <div>
                    <p className="px-3 text-[10px] font-bold uppercase tracking-widest text-[#39E6D0]">
                      Active QuickBite Session
                    </p>
                    <div className="mt-2 space-y-1">{renderLinks(sessionNav)}</div>
                  </div>
                ) : null}
                <div>
                  <p className="px-3 text-[10px] font-bold uppercase tracking-widest text-[#DDF8F2]/65">
                    Platform
                  </p>
                  <div className="mt-2 space-y-1">{renderLinks(globalNav)}</div>
                </div>
              </nav>
            </div>
          </div>
        ) : null}

        {/* Main Workspace */}
        <main className="min-w-0 flex-1 px-4 py-6 lg:px-8">{children}</main>
      </div>
    </div>
  );
}
