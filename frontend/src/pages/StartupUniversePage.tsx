import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Building2,
  Compass,
  Crown,
  Gamepad2,
  Globe2,
  Maximize2,
  MessageSquare,
  Minimize2,
  Moon,
  RotateCcw,
  Sparkles,
  Sun,
  Users,
} from 'lucide-react';
import { companyApi } from '../api/company';
import { gameApi } from '../api/game';
import {
  ELEVEN_CAMPUS_ARENAS,
  RealisticMiniatureCampus,
  type MiniatureBuildingDef,
  type MiniatureTelemetry,
} from '../components/three/environments/RealisticMiniatureCampus';
import { Badge, ErrorBanner, GlassPanel, GlowButton, LoadingBlock } from '../components/ui/Primitives';

function resolveExistingArenaPath(roomId: string, sessionId: string | null): string {
  if (!sessionId) return '/choose-journey';
  switch (roomId) {
    case 'finance':
      return `/sessions/${sessionId}/finance`;
    case 'marketing':
      return `/sessions/${sessionId}/marketing-arena`;
    case 'operations':
      return `/sessions/${sessionId}/decision-arena`;
    case 'boardroom':
    case 'crisis':
      return `/sessions/${sessionId}/boardroom-crisis`;
    case 'learning':
      return `/sessions/${sessionId}/mentor`;
    case 'hq':
      return `/sessions/${sessionId}/hub`;
    default:
      return `/sessions/${sessionId}/decision-arena`;
  }
}

export function StartupUniversePage() {
  const [dayMode, setDayMode] = useState(true);
  const [fullScreen, setFullScreen] = useState(false);
  const [resetSignal, setResetSignal] = useState(0);
  const [selectedBuilding, setSelectedBuilding] = useState<MiniatureBuildingDef>(ELEVEN_CAMPUS_ARENAS[0]!);
  const [telemetry, setTelemetry] = useState<MiniatureTelemetry>({ fps: 60, drawCalls: 0, triangles: 0 });

  const worldQuery = useQuery({
    queryKey: ['game-world-state'],
    queryFn: () => gameApi.getWorldState(),
  });

  const companyQuery = useQuery({
    queryKey: ['company-state'],
    queryFn: () => companyApi.getState(),
  });

  if (worldQuery.isLoading || companyQuery.isLoading) {
    return <LoadingBlock label="Constructing Realistic 3D Miniature Headquarters..." />;
  }

  if (worldQuery.error || companyQuery.error || !worldQuery.data || !companyQuery.data) {
    return <ErrorBanner error={worldQuery.error || companyQuery.error || new Error('Unable to load miniature campus.')} />;
  }

  const world = worldQuery.data;
  const company = companyQuery.data;
  const activeAct = company.room_activity[selectedBuilding.roomId];
  const buildingEmployees = company.employees.filter((e) => e.room_id === selectedBuilding.roomId);
  const buildingAssignments = company.assignments.filter((a) => a.room_id === selectedBuilding.roomId);

  return (
    <div className={fullScreen ? 'fixed inset-0 z-50 overflow-y-auto bg-[#FFFFFF] p-4' : 'mx-auto max-w-7xl space-y-5'}>
      {/* Header Bar */}
      <div className="flex flex-col justify-between gap-3 border-b border-[#C9E4DE] pb-4 lg:flex-row lg:items-end">
        <div>
          <Badge variant="indigo">
            <Globe2 className="h-3.5 w-3.5" />
            <span>Realistic Cutaway 3D Miniature Headquarters · Live Company Sync</span>
          </Badge>
          <h1 className="mt-1.5 text-2xl font-bold text-[#172C2B] sm:text-3xl">
            {company.startup_name} — Architectural Miniature Campus
          </h1>
          <p className="mt-1 text-xs text-[#6F8582]">
            Orbit, pan, zoom, and click any of the 11 cutaway buildings to inspect exposed interiors, active managers,
            assignments, crises, and enter the live 3D Company HQ or existing business arenas.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setDayMode((d) => !d)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs font-semibold text-[#172C2B] hover:bg-[#DDF8F2]"
          >
            {dayMode ? <Moon className="h-3.5 w-3.5 text-[#087F80]" /> : <Sun className="h-3.5 w-3.5 text-[#087F80]" />}
            <span>{dayMode ? 'Night Mode' : 'Day Mode'}</span>
          </button>
          <button
            type="button"
            onClick={() => setResetSignal((n) => n + 1)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs font-semibold text-[#172C2B] hover:bg-[#DDF8F2]"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            <span>Reset Camera</span>
          </button>
          <button
            type="button"
            onClick={() => setFullScreen((f) => !f)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs font-semibold text-[#172C2B] hover:bg-[#DDF8F2]"
          >
            {fullScreen ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
            <span>{fullScreen ? 'Exit Full-Screen' : 'Full-Screen'}</span>
          </button>
          <Link to="/play/hq">
            <GlowButton variant="primary">
              <Building2 className="h-4 w-4" />
              <span>Enter 3D Company HQ</span>
            </GlowButton>
          </Link>
          <Link to="/play/city">
            <GlowButton variant="secondary">
              <Compass className="h-4 w-4" />
              <span>Full 3D Startup City</span>
            </GlowButton>
          </Link>
          <Link to="/play/startup-rush">
            <GlowButton variant="secondary">
              <Gamepad2 className="h-4 w-4" />
              <span>Startup Rush</span>
            </GlowButton>
          </Link>
        </div>
      </div>

      {/* Synchronized Live Company Telemetry Strip */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <GlassPanel className="rounded-2xl p-3.5">
          <div className="flex items-center justify-between text-[11px] text-[#6F8582]">
            <span>Founder Level & HQ</span>
            <Crown className="h-3.5 w-3.5 text-[#087F80]" />
          </div>
          <p className="mt-1 text-base font-bold text-[#172C2B]">
            Lv.{world.level} · Tier {world.hq_tier} (<span className="capitalize">{world.hq_theme}</span>)
          </p>
          <p className="text-[11px] text-[#087F80]">{world.xp} / {world.xp_for_next_level} XP</p>
        </GlassPanel>

        <GlassPanel className="rounded-2xl p-3.5">
          <div className="flex items-center justify-between text-[11px] text-[#6F8582]">
            <span>Live Cash & Turn</span>
            <Sparkles className="h-3.5 w-3.5 text-[#087F80]" />
          </div>
          <p className="mt-1 text-base font-bold text-[#172C2B]">
            ₹{Number(company.cash_balance).toLocaleString('en-IN')} · Turn {company.turn_number}
          </p>
          <p className="text-[11px] text-[#6F8582]">{company.active_customers} Active Customers</p>
        </GlassPanel>

        <GlassPanel className="rounded-2xl p-3.5">
          <div className="flex items-center justify-between text-[11px] text-[#6F8582]">
            <span>Live Company Activity</span>
            <MessageSquare className="h-3.5 w-3.5 text-[#087F80]" />
          </div>
          <p className="mt-1 text-base font-bold text-[#172C2B]">
            {company.unread_count} Unread · {company.open_assignments_count} Open Tasks
          </p>
          <p className="text-[11px] text-[#6F8582]">
            {company.employees.length} Active Staff · {company.active_crises_count} Active Crises
          </p>
        </GlassPanel>

        <GlassPanel className="rounded-2xl p-3.5">
          <div className="flex items-center justify-between text-[11px] text-[#6F8582]">
            <span>3D Performance Telemetry</span>
            <Activity className="h-3.5 w-3.5 text-[#087F80]" />
          </div>
          <p className="mt-1 text-base font-bold text-[#172C2B]">
            {telemetry.fps} FPS · {telemetry.drawCalls} Draws
          </p>
          <p className="text-[11px] text-[#6F8582]">{telemetry.triangles.toLocaleString()} Triangles</p>
        </GlassPanel>
      </div>

      {/* Main Cutaway 3D Diorama + Interactive Building Inspector */}
      <div className="grid gap-4 lg:grid-cols-12">
        <GlassPanel elevated className="overflow-hidden rounded-3xl p-3 lg:col-span-8">
          <RealisticMiniatureCampus
            hqTier={world.hq_tier}
            hqTheme={world.hq_theme}
            dayMode={dayMode}
            roomActivity={company.room_activity}
            selectedBuildingId={selectedBuilding.id}
            onSelectBuilding={setSelectedBuilding}
            onTelemetry={setTelemetry}
            height={fullScreen ? 620 : 500}
            resetSignal={resetSignal}
          />
        </GlassPanel>

        {/* Selected Building Inspector */}
        <GlassPanel elevated className="flex flex-col justify-between space-y-4 rounded-3xl p-5 lg:col-span-4">
          <div className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] font-bold uppercase tracking-wider text-[#087F80]">
                {selectedBuilding.department}
              </span>
              <Badge variant={activeAct?.crisis_active ? 'rose' : activeAct?.meeting_active ? 'amber' : 'emerald'}>
                {activeAct?.crisis_active ? <AlertTriangle className="h-3 w-3" /> : null}
                <span>{activeAct?.status_label || 'Operating Normally'}</span>
              </Badge>
            </div>

            <div>
              <h2 className="text-xl font-bold text-[#172C2B]">{selectedBuilding.name}</h2>
              <p className="mt-1 text-xs text-[#6F8582]">{selectedBuilding.description}</p>
            </div>

            {/* Employees in Selected Building */}
            <div className="rounded-2xl border border-[#C9E4DE] bg-[#FFFFFF] p-3">
              <p className="mb-2 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#6F8582]">
                <Users className="h-3.5 w-3.5 text-[#087F80]" />
                <span>Staff Inside ({buildingEmployees.length})</span>
              </p>
              {buildingEmployees.length > 0 ? (
                <div className="space-y-2">
                  {buildingEmployees.map((emp) => (
                    <div key={emp.id} className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-2 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-[#172C2B]">{emp.name}</span>
                        <span className="rounded-full bg-[#DDF8F2] px-2 py-0.5 text-[10px] text-[#172C2B]">
                          {emp.work_status.replace(/_/g, ' ')}
                        </span>
                      </div>
                      <p className="text-[11px] text-[#6F8582]">{emp.role_title}</p>
                      <p className="mt-0.5 text-[11px] text-[#172C2B]">{emp.current_task}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-[#6F8582]">No assigned staff inside yet—visit HR to hire.</p>
              )}
            </div>

            {/* Active Assignments in Building */}
            <div className="rounded-2xl border border-[#C9E4DE] bg-[#FFFFFF] p-3">
              <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-[#6F8582]">
                Active Work Assignments ({buildingAssignments.filter((a) => a.status !== 'completed').length})
              </p>
              {buildingAssignments.length > 0 ? (
                <div className="space-y-1.5">
                  {buildingAssignments.map((a) => (
                    <div key={a.id} className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-2 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-[#172C2B]">{a.title}</span>
                        <span className="text-[10px] font-bold uppercase text-[#087F80]">{a.status}</span>
                      </div>
                      <p className="mt-0.5 text-[11px] text-[#6F8582]">{a.objective}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-[#6F8582]">No open assignments in this wing right now.</p>
              )}
            </div>
          </div>

          <div className="space-y-2 border-t border-[#C9E4DE] pt-3">
            <Link to={`/play/hq?room=${selectedBuilding.roomId}`} className="block">
              <GlowButton variant="primary" className="w-full justify-center">
                <Building2 className="h-4 w-4" />
                <span>Enter 3D Interior & Talk to Staff</span>
              </GlowButton>
            </Link>
            <Link
              to={resolveExistingArenaPath(selectedBuilding.roomId, company.session_id)}
              className="block"
            >
              <GlowButton variant="secondary" className="w-full justify-center">
                <span>Open Full {selectedBuilding.department} Arena</span>
                <ArrowRight className="h-4 w-4" />
              </GlowButton>
            </Link>
          </div>
        </GlassPanel>
      </div>

      {/* Quick 11-Building Selector Strip (Accessible + Click-to-Focus) */}
      <div className="grid gap-2.5 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
        {ELEVEN_CAMPUS_ARENAS.map((b) => {
          const act = company.room_activity[b.roomId];
          const isSelected = selectedBuilding.id === b.id;
          return (
            <button
              key={b.id}
              type="button"
              onClick={() => setSelectedBuilding(b)}
              className={`rounded-2xl border p-3 text-left transition ${
                isSelected
                  ? 'border-[#12B8AE]/45 bg-[#087F80]/12 text-[#FFFFFF]'
                  : 'border-[#C9E4DE] bg-[#FFFFFF] text-[#6F8582] hover:border-[#C9E4DE]'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-[10px] font-bold uppercase tracking-wider text-[#087F80]">{b.department}</span>
                {act?.crisis_active ? (
                  <span className="rounded-full bg-[#F43F5E]/20 px-1.5 py-0.5 text-[10px] font-bold text-[#FDA4AF]">
                    CRISIS
                  </span>
                ) : act?.unread_messages ? (
                  <span className="rounded-full bg-[#DDF8F2] px-1.5 py-0.5 text-[10px] font-bold text-[#BAE6FD]">
                    {act.unread_messages} msg
                  </span>
                ) : null}
              </div>
              <p className="mt-1 text-sm font-bold text-[#172C2B]">{b.name}</p>
            </button>
          );
        })}
      </div>
    </div>
  );
}
