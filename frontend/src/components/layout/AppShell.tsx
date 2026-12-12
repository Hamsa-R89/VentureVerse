import React, { useState } from 'react';
import { Link, NavLink, useNavigate, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  AlertTriangle,
  BarChart3,
  BookOpen,
  Compass,
  GitCompare,
  Layers,
  LayoutDashboard,
  LogOut,
  Megaphone,
  Menu,
  MessageSquare,
  Network,
  Sliders,
  Trophy,
  UserCircle,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { sessionApi } from '../../api/services';
import { formatINR } from '../../lib/format';

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const { sessionId } = useParams<{ sessionId?: string }>();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const sessionQuery = useQuery({
    queryKey: ['session', sessionId],
    queryFn: () => sessionApi.get(sessionId!),
    enabled: Boolean(sessionId),
    staleTime: 10_000,
  });

  const sessionNav: NavItem[] = sessionId
    ? [
        { to: `/sessions/${sessionId}/hub`, label: 'Startup Hub', icon: LayoutDashboard },
        { to: `/sessions/${sessionId}/connect-the-dots`, label: 'Connect the Dots', icon: Network },
        { to: `/sessions/${sessionId}/decision-arena`, label: 'Decision Arena', icon: Sliders },
        { to: `/sessions/${sessionId}/marketing-arena`, label: 'Marketing Arena', icon: Megaphone },
        { to: `/sessions/${sessionId}/boardroom-crisis`, label: 'Boardroom Crisis', icon: AlertTriangle },
        { to: `/sessions/${sessionId}/mentor`, label: 'Business Mentor AI', icon: MessageSquare },
        { to: `/sessions/${sessionId}/frameworks`, label: 'Theory to Reality', icon: Layers },
        { to: `/sessions/${sessionId}/reflections`, label: 'Reflections & Eval', icon: BookOpen },
        { to: `/sessions/${sessionId}/results`, label: 'Session Results', icon: Trophy },
      ]
    : [];

  const globalNav: NavItem[] = [
    { to: '/onboarding', label: 'Scenarios & Sessions', icon: Compass },
    { to: '/progress', label: 'Learning Progress', icon: BarChart3 },
    { to: '/compare', label: 'Replay & Compare', icon: GitCompare },
    { to: '/profile', label: 'Learner Profile', icon: UserCircle },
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
        className={({ isActive }) =>
          `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
            isActive
              ? 'bg-indigo-50 text-indigo-700'
              : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
          }`
        }
      >
        <Icon className="h-4 w-4 shrink-0" />
        <span className="truncate">{label}</span>
      </NavLink>
    ));

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-xs">
        <div className="mx-auto flex h-14 max-w-[1440px] items-center justify-between px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label="Toggle navigation"
              onClick={() => setMobileOpen((v) => !v)}
              className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <Link to="/onboarding" className="flex items-center gap-2 font-bold text-slate-900">
              <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-indigo-600 text-xs font-extrabold text-white">
                VV
              </span>
              <span className="text-base tracking-tight">VentureVerse</span>
            </Link>
            {sessionQuery.data ? (
              <div className="hidden items-center gap-2 border-l border-slate-200 pl-3 text-xs text-slate-600 md:flex">
                <span className="font-semibold text-slate-900">
                  QuickBite #{sessionQuery.data.session_number}
                </span>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 font-medium">
                  Turn {sessionQuery.data.current_turn}
                </span>
                {state ? (
                  <span className="rounded-full bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-700 tabular-nums">
                    Cash: {formatINR(state.cash_balance)}
                  </span>
                ) : null}
              </div>
            ) : null}
          </div>

          <div className="flex items-center gap-3">
            <Link
              to="/profile"
              className="hidden text-right text-xs sm:block hover:opacity-80"
            >
              <p className="font-semibold text-slate-900">{user?.full_name}</p>
              <p className="text-slate-500">{user?.email}</p>
            </Link>
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span>Sign out</span>
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto flex max-w-[1440px]">
        {/* Desktop Sidebar */}
        <aside className="hidden w-64 shrink-0 border-r border-slate-200 bg-white lg:block">
          <div className="sticky top-14 flex h-[calc(100vh-3.5rem)] flex-col justify-between overflow-y-auto p-4">
            <nav aria-label="Primary navigation" className="space-y-6">
              {sessionNav.length > 0 ? (
                <div>
                  <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Active Simulation
                  </p>
                  <div className="mt-2 space-y-1">{renderLinks(sessionNav)}</div>
                </div>
              ) : null}

              <div>
                <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Learner Platform
                </p>
                <div className="mt-2 space-y-1">{renderLinks(globalNav)}</div>
              </div>
            </nav>

            <div className="rounded-lg bg-slate-50 p-3 text-[11px] text-slate-500">
              All business metrics are calculated deterministically by the VentureVerse backend.
            </div>
          </div>
        </aside>

        {/* Mobile Drawer */}
        {mobileOpen ? (
          <div className="fixed inset-0 z-40 flex lg:hidden">
            <div className="fixed inset-0 bg-slate-900/40" onClick={() => setMobileOpen(false)} />
            <div className="relative z-50 flex w-72 flex-col bg-white p-4 shadow-xl">
              <div className="mb-4 flex items-center justify-between">
                <span className="font-bold text-slate-900">Navigation</span>
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg p-1 text-slate-500 hover:bg-slate-100"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              <nav className="space-y-5 overflow-y-auto">
                {sessionNav.length > 0 ? (
                  <div>
                    <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      Active Simulation
                    </p>
                    <div className="mt-2 space-y-1">{renderLinks(sessionNav)}</div>
                  </div>
                ) : null}
                <div>
                  <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Learner Platform
                  </p>
                  <div className="mt-2 space-y-1">{renderLinks(globalNav)}</div>
                </div>
              </nav>
            </div>
          </div>
        ) : null}

        {/* Main Content */}
        <main className="min-w-0 flex-1 px-4 py-6 lg:px-8">{children}</main>
      </div>
    </div>
  );
}
