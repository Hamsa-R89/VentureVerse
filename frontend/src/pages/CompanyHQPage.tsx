import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ArrowRight,
  Bell,
  Building2,
  CheckCircle2,
  Compass,
  Gamepad2,
  Globe2,
  Laptop,
  MessageSquare,
  Moon,
  Pause,
  Play,
  Send,
  ShieldCheck,
  Sparkles,
  Sun,
  UserPlus,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import {
  companyApi,
  type ConfirmDecisionResponse,
  type NaturalLanguageDecision,
} from '../api/company';
import { soundEngine } from '../game/audio/soundEngine';
import { CompanyHQCanvas, type HQCanvasTelemetry } from '../game/companyHQ/CompanyHQCanvas';
import {
  CompanyHQController,
  HQ_FLOOR_LABELS,
  HQ_ROOMS,
  type HQFloorIndex,
  type HQPlayerState,
} from '../game/companyHQ/hqEngine';
import {
  BoardroomPanel,
  DelegationPanel,
  DepartmentsWorkPanel,
  JourneyAndBudgetPanel,
  MultiDeptCrisisPanel,
} from '../components/company/FounderGameplayPanels';
import { LiveScenariosPanel } from '../components/company/LiveScenariosPanel';
import { Badge, ErrorBanner, GlassPanel, GlowButton, LoadingBlock } from '../components/ui/Primitives';

type TerminalTab =
  | 'scenarios'
  | 'journey'
  | 'messages'
  | 'delegate'
  | 'boardroom'
  | 'crisis'
  | 'departments'
  | 'assignments'
  | 'team'
  | 'arenas';

export function CompanyHQPage() {
  const [searchParams] = useSearchParams();
  const initialRoom = searchParams.get('room');
  const queryClient = useQueryClient();

  const [dayMode, setDayMode] = useState(true);
  const [activeFloor, setActiveFloor] = useState<HQFloorIndex>(0);
  const [difficulty, setDifficulty] = useState<'beginner' | 'growing' | 'advanced'>('beginner');
  const [showBriefing, setShowBriefing] = useState(true);
  const [paused, setPaused] = useState(false);
  const [muted, setMuted] = useState(soundEngine.isMuted());
  const [terminalOpen, setTerminalOpen] = useState(false);
  const [terminalTab, setTerminalTab] = useState<TerminalTab>('messages');
  const [selectedEmployeeId, setSelectedEmployeeId] = useState<string | null>(null);
  const [messageInput, setMessageInput] = useState('');
  const [lastOutcome, setLastOutcome] = useState<ConfirmDecisionResponse | null>(null);
  const [telemetry, setTelemetry] = useState<HQCanvasTelemetry>({ fps: 60, drawCalls: 0, triangles: 0 });

  // Hire employee form state
  const [hireName, setHireName] = useState('');
  const [hireRole, setHireRole] = useState('');
  const [hireDept, setHireDept] = useState<'Marketing' | 'Finance' | 'Sales' | 'Product' | 'Operations' | 'HR' | 'Support'>('Marketing');
  const [hireSalary, setHireSalary] = useState('45000');

  const companyQuery = useQuery({
    queryKey: ['company-state'],
    queryFn: () => companyApi.getState(),
  });

  const journeyQuery = useQuery({
    queryKey: ['founder-journey', companyQuery.data?.session_id],
    queryFn: () => companyApi.getJourney(companyQuery.data?.session_id),
    enabled: Boolean(companyQuery.data?.session_id),
  });

  const controllerRef = useRef<CompanyHQController>(new CompanyHQController([]));
  const [playerState, setPlayerState] = useState<HQPlayerState>(() => ({ ...controllerRef.current.player }));
  const teleportedInitialRef = useRef(false);

  const company = companyQuery.data;

  useEffect(() => {
    if (!company) return;
    controllerRef.current.updateEmployees(company.employees);
    if (!selectedEmployeeId && company.employees.length > 0) {
      const fin = company.employees.find((e) => e.role_key === 'finance_manager') ?? company.employees[0];
      if (fin) setSelectedEmployeeId(fin.id);
    }
    if (initialRoom && !teleportedInitialRef.current) {
      teleportedInitialRef.current = true;
      controllerRef.current.teleportToRoom(initialRoom);
      setActiveFloor(controllerRef.current.player.floor);
      setPlayerState({ ...controllerRef.current.player });
    }
  }, [company, initialRoom, selectedEmployeeId]);

  const sendMessageMutation = useMutation({
    mutationFn: (payload: { employee_id: string; body: string }) =>
      companyApi.sendMessage({
        session_id: company?.session_id,
        employee_id: payload.employee_id,
        body: payload.body,
      }),
    onSuccess: () => {
      setMessageInput('');
      soundEngine.play('interact');
      queryClient.invalidateQueries({ queryKey: ['company-state'] });
    },
  });

  const confirmDecisionMutation = useMutation({
    mutationFn: (decisionId: string) => companyApi.confirmDecision(decisionId),
    onSuccess: (res) => {
      setLastOutcome(res);
      soundEngine.play('achievement');
      queryClient.invalidateQueries({ queryKey: ['company-state'] });
      queryClient.invalidateQueries({ queryKey: ['game-world-state'] });
    },
  });

  const cancelDecisionMutation = useMutation({
    mutationFn: (decisionId: string) => companyApi.cancelDecision(decisionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['company-state'] });
    },
  });

  const hireMutation = useMutation({
    mutationFn: () =>
      companyApi.hireEmployee({
        session_id: company?.session_id,
        name: hireName.trim(),
        role_title: hireRole.trim(),
        department: hireDept,
        salary_inr: Number(hireSalary),
      }),
    onSuccess: () => {
      setHireName('');
      setHireRole('');
      soundEngine.play('achievement');
      queryClient.invalidateQueries({ queryKey: ['company-state'] });
    },
  });

  const activeEmployee = useMemo(() => {
    if (!company) return null;
    return company.employees.find((e) => e.id === selectedEmployeeId) ?? company.employees[0] ?? null;
  }, [company, selectedEmployeeId]);

  const threadMessages = useMemo(() => {
    if (!company || !activeEmployee) return [];
    return company.messages.filter((m) => m.employee_id === activeEmployee.id);
  }, [company, activeEmployee]);

  const nearbyEmployee = useMemo(() => {
    if (!company || !playerState.nearbyEmployeeId) return null;
    return company.employees.find((e) => e.id === playerState.nearbyEmployeeId) ?? null;
  }, [company, playerState.nearbyEmployeeId]);

  const currentRoom = useMemo(
    () => HQ_ROOMS.find((r) => r.id === playerState.currentRoomId) ?? HQ_ROOMS[1]!,
    [playerState.currentRoomId],
  );

  if (companyQuery.isLoading) {
    return <LoadingBlock label="Entering Your 3D Startup Headquarters..." />;
  }

  if (companyQuery.error || !company) {
    return <ErrorBanner error={companyQuery.error || new Error('Unable to load 3D Company Headquarters.')} />;
  }

  function handleJumpToRoom(roomId: string) {
    controllerRef.current.teleportToRoom(roomId);
    setActiveFloor(controllerRef.current.player.floor);
    setPlayerState({ ...controllerRef.current.player });
    soundEngine.play('lane');
    const empInRoom = company?.employees.find((e) => e.room_id === roomId);
    if (empInRoom) setSelectedEmployeeId(empInRoom.id);
  }

  function handleSwitchFloor(floor: HQFloorIndex) {
    controllerRef.current.switchFloor(floor);
    setActiveFloor(floor);
    setPlayerState({ ...controllerRef.current.player });
    soundEngine.play('lane');
  }

  function handleOpenEmployeeChat(employeeId: string) {
    setSelectedEmployeeId(employeeId);
    setTerminalTab('messages');
    setTerminalOpen(true);
  }

  function handleToggleSit(seated: boolean, roomId: string) {
    if (seated) {
      const empInRoom = company?.employees.find((e) => e.room_id === roomId);
      if (empInRoom) setSelectedEmployeeId(empInRoom.id);
      setTerminalTab('messages');
      setTerminalOpen(true);
    }
  }

  function handleSendReply(e: React.FormEvent) {
    e.preventDefault();
    if (!activeEmployee || messageInput.trim().length < 2) return;
    sendMessageMutation.mutate({ employee_id: activeEmployee.id, body: messageInput.trim() });
  }

  const pendingForActive = company.pending_decisions.filter(
    (d) => d.department === activeEmployee?.department || !activeEmployee,
  );

  return (
    <div className="mx-auto max-w-[1440px] space-y-3">
      {/* Compact Game-First Top HUD */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-[#39E6D0]/35 bg-[#073B3A]/92 px-4 py-2.5 backdrop-blur-md">
        <div className="flex flex-wrap items-center gap-2.5">
          <Badge variant="indigo">
            <Building2 className="h-3.5 w-3.5" />
            <span>{company.startup_name} · 3D HQ</span>
          </Badge>
          <span className="rounded-xl border border-[#39E6D0]/30 bg-[#087F80]/10 px-2.5 py-1 text-xs font-bold text-[#A7F3D0]">
            ₹{Number(company.cash_balance).toLocaleString('en-IN')} · Turn {company.turn_number}
          </span>
          <span className="rounded-xl border border-[#39E6D0]/35 bg-[#0B5552] px-2.5 py-1 text-xs text-[#DDF8F2]">
            Zone: <strong className="text-[#FFFFFF]">{currentRoom.label}</strong>
          </span>
          <span className="hidden rounded-xl border border-[#39E6D0]/30 bg-[#087F80]/10 px-2.5 py-1 text-xs font-semibold text-[#DDF8F2] xl:inline-flex">
            Ch.{company.story_chapter}: {company.story_chapters[company.story_chapter - 1]?.title}
          </span>
          <span className="hidden rounded-lg bg-[#0B5552] px-2 py-1 text-[11px] font-mono text-[#DDF8F2] lg:inline">
            {telemetry.fps} FPS
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => {
              setTerminalTab('journey');
              setTerminalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#39E6D0]/40 bg-[#087F80]/15 px-3 py-1.5 text-xs font-bold text-[#DDF8F2] hover:bg-[#087F80]/25"
          >
            <Sparkles className="h-3.5 w-3.5" />
            <span>
              Stage {journeyQuery.data?.current_stage ?? 1}/15 ({journeyQuery.data?.completed_count ?? 2} Done)
            </span>
          </button>

          <button
            type="button"
            onClick={() => {
              setTerminalTab('scenarios');
              setTerminalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#39E6D0]/45 bg-[#087F80]/15 px-3 py-1.5 text-xs font-bold text-[#99F6E4] hover:bg-[#087F80]/25"
          >
            <MessageSquare className="h-3.5 w-3.5" />
            <span>Live Events</span>
          </button>

          <button
            type="button"
            onClick={() => {
              setTerminalTab('messages');
              setTerminalOpen((o) => !o);
            }}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#39E6D0]/40 bg-[#087F80]/15 px-3 py-1.5 text-xs font-bold text-[#BAE6FD] hover:bg-[#087F80]/25"
          >
            <Bell className="h-3.5 w-3.5" />
            <span>Inbox ({company.unread_count})</span>
          </button>

          <button
            type="button"
            onClick={() => {
              const res = controllerRef.current.toggleSit();
              handleToggleSit(res.seated, res.roomId);
              setPlayerState({ ...controllerRef.current.player });
            }}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#39E6D0]/40 bg-[#087F80]/15 px-3 py-1.5 text-xs font-bold text-[#A7F3D0] hover:bg-[#087F80]/25"
          >
            <Laptop className="h-3.5 w-3.5" />
            <span>{playerState.seatedDeskId ? 'Stand Up (F)' : 'Workstation (F)'}</span>
          </button>

          <select
            aria-label="Difficulty Mode"
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value as 'beginner' | 'growing' | 'advanced')}
            className="rounded-xl border border-[#39E6D0]/40 bg-[#0B5552] px-2.5 py-1.5 text-xs font-semibold text-[#FFFFFF]"
          >
            <option value="beginner" className="bg-[#073B3A]/92">Beginner Founder</option>
            <option value="growing" className="bg-[#073B3A]/92">Growing Founder</option>
            <option value="advanced" className="bg-[#073B3A]/92">Advanced Founder</option>
          </select>

          <button
            type="button"
            onClick={() => setDayMode((d) => !d)}
            className="rounded-xl border border-[#39E6D0]/40 bg-[#0B5552] p-1.5 text-[#FFFFFF] hover:bg-[#0B5552]"
            title="Toggle Day / Night Lighting"
          >
            {dayMode ? <Moon className="h-4 w-4 text-[#39E6D0]" /> : <Sun className="h-4 w-4 text-[#39E6D0]" />}
          </button>

          <button
            type="button"
            onClick={() => {
              const next = !muted;
              soundEngine.setMuted(next);
              setMuted(next);
            }}
            className="rounded-xl border border-[#39E6D0]/40 bg-[#0B5552] p-1.5 text-[#FFFFFF] hover:bg-[#0B5552]"
            title="Toggle Sound Effects"
          >
            {muted ? <VolumeX className="h-4 w-4 text-[#DDF8F2]" /> : <Volume2 className="h-4 w-4 text-[#39E6D0]" />}
          </button>

          <Link to="/universe">
            <GlowButton variant="secondary" className="px-3 py-1.5 text-xs">
              <Globe2 className="h-3.5 w-3.5" />
              <span>Miniature HQ</span>
            </GlowButton>
          </Link>

          <button
            type="button"
            onClick={() => setPaused((p) => !p)}
            className="inline-flex items-center gap-1 rounded-xl border border-[#39E6D0]/40 bg-[#0B5552] px-2.5 py-1.5 text-xs font-semibold text-[#FFFFFF] hover:bg-[#0B5552]"
          >
            {paused ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
            <span>Menu</span>
          </button>
        </div>
      </div>

      {/* Secretary Daily Briefing Banner (Beginner-Friendly Coordinator) */}
      {showBriefing ? (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-[#39E6D0]/35 bg-[#0B5552] px-4 py-2 text-xs text-[#DDF8F2]">
          <p>
            <strong className="text-[#FFFFFF]">Meera Kapoor (Secretary):</strong> Good morning, Founder! You have{' '}
            <strong className="text-[#FFFFFF]">{company.unread_count} unread messages</strong> and{' '}
            <strong className="text-[#FFFFFF]">{company.open_assignments_count} open tasks</strong>.{' '}
            {difficulty === 'beginner'
              ? 'Walk down the sunlit corridor into any glass office cabin, press F at a desk to work, or click a floor button below.'
              : 'Use the elevator to inspect all 3 floors and coordinate your managers.'}
          </p>
          <button
            type="button"
            onClick={() => setShowBriefing(false)}
            className="rounded-lg bg-[#0B5552] px-2 py-0.5 text-[11px] font-semibold text-[#DDF8F2] hover:bg-white/20"
          >
            Dismiss
          </button>
        </div>
      ) : null}

      {/* Main 3D Playable Company Canvas + Interactive Overlays */}
      <div className="relative overflow-hidden rounded-3xl border border-[#39E6D0]/35 bg-[#073B3A]/92">
        <CompanyHQCanvas
          controllerRef={controllerRef}
          activeFloor={activeFloor}
          employees={company.employees}
          roomActivity={company.room_activity}
          dayMode={dayMode}
          paused={paused}
          onPlayerUpdate={setPlayerState}
          onInteractEmployee={handleOpenEmployeeChat}
          onToggleSit={handleToggleSit}
          onTogglePause={() => setPaused((p) => !p)}
          onTelemetry={setTelemetry}
        />

        {/* 3-Floor Elevator & Current Floor Cabins Strip (Top-Left inside 3D view) */}
        <div className="absolute left-3 top-3 flex max-w-[74%] flex-col gap-1.5">
          <div className="flex flex-wrap items-center gap-1.5">
            {([0, 1, 2] as const).map((fl) => (
              <button
                key={fl}
                type="button"
                onClick={() => handleSwitchFloor(fl)}
                className={`rounded-xl border px-2.5 py-1 text-[11px] font-bold backdrop-blur-md transition ${
                  activeFloor === fl
                    ? 'border-[#39E6D0]/45 bg-[#087F80] text-[#073B3A] font-bold shadow-sm'
                    : 'border-[#39E6D0]/40 bg-[#073B3A]/92 text-[#DDF8F2] hover:border-[#39E6D0]/60'
                }`}
              >
                Floor {fl + 1}: {HQ_FLOOR_LABELS[fl].name}
              </button>
            ))}
          </div>
          <div className="flex flex-wrap gap-1.5">
            {HQ_ROOMS.filter((r) => r.floor === activeFloor).map((r) => {
              const act = company.room_activity[r.id];
              const active = playerState.currentRoomId === r.id;
              return (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => handleJumpToRoom(r.id)}
                  className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold backdrop-blur-md transition ${
                    active
                      ? 'border-[#39E6D0]/45 bg-[#087F80] text-[#073B3A] font-bold shadow-sm'
                      : 'border-[#39E6D0]/40 bg-[#073B3A]/92 text-[#FFFFFF] hover:border-[#39E6D0]/45'
                  }`}
                >
                  {r.label}
                  {act?.unread_messages ? (
                    <span className="ml-1 inline-block rounded-full bg-[#087F80] px-1.5 text-[9px] font-bold text-[#073B3A] font-bold">
                      {act.unread_messages}
                    </span>
                  ) : null}
                </button>
              );
            })}
          </div>
        </div>

        {/* Bottom Contextual Interaction Prompts */}
        <div className="pointer-events-none absolute inset-x-0 bottom-3 flex flex-col items-center gap-2 px-4">
          {nearbyEmployee ? (
            <div className="pointer-events-auto flex items-center gap-3 rounded-2xl border border-[#39E6D0]/50 bg-[#073B3A]/92 px-4 py-2.5 shadow-xl backdrop-blur-md">
              <div>
                <p className="text-xs font-bold text-[#FFFFFF]">
                  {nearbyEmployee.name} · <span className="text-[#39E6D0]">{nearbyEmployee.role_title}</span>
                </p>
                <p className="text-[11px] text-[#DDF8F2]">{nearbyEmployee.current_task}</p>
              </div>
              <GlowButton
                variant="primary"
                className="px-3 py-1.5 text-xs"
                onClick={() => handleOpenEmployeeChat(nearbyEmployee.id)}
              >
                <MessageSquare className="h-3.5 w-3.5" />
                <span>[E] Talk & Reply</span>
              </GlowButton>
            </div>
          ) : null}

          <div className="flex flex-wrap items-center justify-center gap-3 rounded-full border border-[#39E6D0]/35 bg-[#073B3A]/92 px-4 py-1.5 text-[11px] text-[#DDF8F2] backdrop-blur-md">
            <span><strong>WASD/Arrows</strong> Move</span>
            <span><strong>Shift</strong> Run</span>
            <span><strong>Space</strong> Jump</span>
            <span><strong>Mouse Drag</strong> Orbit</span>
            <span><strong>F</strong> Sit &amp; Workstation</span>
            <span><strong>E</strong> Talk to Manager</span>
            <span><strong>Esc</strong> Pause</span>
            <span className="rounded-full bg-[#0B5552] px-2 py-0.5 text-[10px] capitalize text-[#39E6D0]">
              Posture: {playerState.posture}
            </span>
          </div>
        </div>

        {/* Workstation & AI Employee Messaging Drawer */}
        {terminalOpen ? (
          <div className="absolute inset-y-3 right-3 z-20 flex w-[94%] max-w-[520px] flex-col overflow-hidden rounded-2xl border border-[#39E6D0]/40 bg-[#073B3A]/92 shadow-2xl backdrop-blur-xl">
            <div className="flex items-center justify-between border-b border-[#39E6D0]/35 px-4 py-3">
              <div className="flex items-center gap-2">
                <Laptop className="h-4 w-4 text-[#39E6D0]" />
                <div>
                  <h2 className="text-sm font-bold text-[#FFFFFF]">Founder Workstation Terminal</h2>
                  <p className="text-[11px] text-[#DDF8F2]">
                    {company.startup_name} · Natural-Language Decisions &amp; Live Staff
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setTerminalOpen(false)}
                className="rounded-lg p-1 text-[#DDF8F2] hover:bg-[#0B5552] hover:text-[#FFFFFF]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {/* Tabs */}
            <div className="flex flex-wrap gap-1 border-b border-[#39E6D0]/35 bg-[#0B5552] px-2 py-2 text-[11px] font-semibold">
              {(
                [
                  ['scenarios', 'Live Events'],
                  ['journey', '15-Stage Journey'],
                  ['messages', `Messages (${company.unread_count})`],
                  ['delegate', 'Delegate'],
                  ['boardroom', 'Boardroom'],
                  ['crisis', 'Crisis'],
                  ['departments', '7 Depts & AI'],
                  ['assignments', `Tasks (${company.open_assignments_count})`],
                  ['team', `Team (${company.employees.length})`],
                  ['arenas', 'Arenas'],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setTerminalTab(key)}
                  className={`rounded-lg px-2 py-1 transition ${
                    terminalTab === key
                      ? 'bg-[#087F80]/20 text-[#39E6D0] ring-1 ring-[#39E6D0]/40'
                      : 'text-[#DDF8F2] hover:bg-[#0B5552] hover:text-[#FFFFFF]'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {/* Tab Content */}
            <div className="flex-1 overflow-y-auto p-4">
              {terminalTab === 'scenarios' ? <LiveScenariosPanel company={company} /> : null}
              {terminalTab === 'journey' ? (
                <JourneyAndBudgetPanel
                  company={company}
                  onJumpToTabAndRoom={(tab, room) => {
                    handleJumpToRoom(room);
                    setTerminalTab(tab as TerminalTab);
                  }}
                />
              ) : null}

              {terminalTab === 'delegate' ? <DelegationPanel company={company} /> : null}
              {terminalTab === 'boardroom' ? <BoardroomPanel company={company} /> : null}
              {terminalTab === 'crisis' ? <MultiDeptCrisisPanel company={company} /> : null}
              {terminalTab === 'departments' ? <DepartmentsWorkPanel company={company} /> : null}
              {terminalTab === 'messages' ? (
                <div className="space-y-3">
                  {/* Manager Selector */}
                  <div className="flex gap-1.5 overflow-x-auto pb-1">
                    {company.employees.map((emp) => (
                      <button
                        key={emp.id}
                        type="button"
                        onClick={() => setSelectedEmployeeId(emp.id)}
                        className={`shrink-0 rounded-xl border px-2.5 py-1.5 text-left text-[11px] transition ${
                          activeEmployee?.id === emp.id
                            ? 'border-[#39E6D0]/45 bg-[#087F80]/15 text-[#FFFFFF]'
                            : 'border-[#39E6D0]/35 bg-[#0B5552] text-[#DDF8F2] hover:border-white/25'
                        }`}
                      >
                        <p className="font-bold">{emp.name}</p>
                        <p className="text-[10px] opacity-80">{emp.role_title}</p>
                      </button>
                    ))}
                  </div>

                  {/* Real Simulation Outcome Banner */}
                  {lastOutcome ? (
                    <div className="rounded-2xl border border-[#39E6D0]/50 bg-[#087F80]/15 p-3 text-xs text-[#ECFDF5]">
                      <p className="flex items-center gap-1.5 font-bold">
                        <CheckCircle2 className="h-4 w-4 text-[#39E6D0]" />
                        <span>Decision Executed in Deterministic Simulation (Turn {lastOutcome.turn_after})</span>
                      </p>
                      <p className="mt-1">
                        Cash: ₹{Number(lastOutcome.cash_before).toLocaleString('en-IN')} →{' '}
                        <strong>₹{Number(lastOutcome.cash_after).toLocaleString('en-IN')}</strong> · +
                        {lastOutcome.xp_awarded} XP
                      </p>
                    </div>
                  ) : null}

                  {/* Pending Natural-Language Decision Confirmation Cards */}
                  {pendingForActive.map((dec: NaturalLanguageDecision) => (
                    <div
                      key={dec.id}
                      className="rounded-2xl border border-[#39E6D0]/50 bg-[#087F80]/10 p-3.5 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="flex items-center gap-1 font-bold text-[#DDF8F2]">
                          <ShieldCheck className="h-4 w-4" />
                          <span>Validated Business Operation Proposal</span>
                        </span>
                        <Badge variant="amber">{dec.parsed_intent.replace(/_/g, ' ')}</Badge>
                      </div>
                      <p className="mt-1.5 text-[#FFFFFF]">{dec.validation_notes}</p>
                      <div className="mt-3 flex gap-2">
                        <GlowButton
                          variant="primary"
                          className="flex-1 justify-center py-1.5 text-xs"
                          disabled={confirmDecisionMutation.isPending}
                          onClick={() => confirmDecisionMutation.mutate(dec.id)}
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          <span>
                            {confirmDecisionMutation.isPending ? 'Executing...' : 'Confirm & Execute Decision'}
                          </span>
                        </GlowButton>
                        <button
                          type="button"
                          onClick={() => cancelDecisionMutation.mutate(dec.id)}
                          className="rounded-xl border border-[#39E6D0]/40 bg-[#0B5552] px-3 py-1.5 text-xs text-[#DDF8F2] hover:bg-[#0B5552]"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  ))}

                  {/* Threaded Messages */}
                  <div className="space-y-2.5">
                    {threadMessages.length > 0 ? (
                      threadMessages.map((m) => (
                        <div
                          key={m.id}
                          className={`rounded-2xl p-3 text-xs ${
                            m.sender_type === 'founder'
                              ? 'ml-6 border border-[#39E6D0]/30 bg-[#087F80]/10 text-[#FFFFFF]'
                              : 'mr-4 border border-[#39E6D0]/35 bg-[#0B5552] text-[#DDF8F2]'
                          }`}
                        >
                          <div className="mb-1 flex items-center justify-between text-[10px] text-[#DDF8F2]">
                            <span className="font-bold text-[#FFFFFF]">
                              {m.sender_name} · {m.sender_role}
                            </span>
                            <span className="uppercase">{m.ai_source}</span>
                          </div>
                          <p className="leading-relaxed">{m.body}</p>
                        </div>
                      ))
                    ) : (
                      <p className="rounded-xl border border-[#39E6D0]/35 bg-[#0B5552] p-3 text-xs text-[#DDF8F2]">
                        Start a conversation with {activeEmployee?.name} ({activeEmployee?.role_title}). Try typing a
                        natural-language business instruction like: &ldquo;Reduce unnecessary operating costs by 10%,
                        but don&apos;t reduce employee salaries.&rdquo;
                      </p>
                    )}
                  </div>

                  {/* Natural-Language Reply Input */}
                  <form onSubmit={handleSendReply} className="space-y-2 pt-2">
                    <textarea
                      rows={2}
                      value={messageInput}
                      onChange={(e) => setMessageInput(e.target.value)}
                      placeholder={`Reply to ${activeEmployee?.name ?? 'manager'} or type a business decision (e.g. "Reduce unnecessary operating costs by 10%, don't reduce salaries")...`}
                      className="w-full rounded-xl border border-[#39E6D0]/40 bg-[#073B3A]/92 px-3 py-2 text-xs text-[#FFFFFF] placeholder:text-[#64748B] focus:border-[#39E6D0]/45 focus:outline-none"
                    />
                    {sendMessageMutation.error ? <ErrorBanner error={sendMessageMutation.error} /> : null}
                    <GlowButton
                      type="submit"
                      variant="primary"
                      disabled={sendMessageMutation.isPending || messageInput.trim().length < 2}
                      className="w-full justify-center py-2 text-xs"
                    >
                      <Send className="h-3.5 w-3.5" />
                      <span>
                        {sendMessageMutation.isPending ? 'Sending & Validating...' : 'Send Reply / Propose Decision'}
                      </span>
                    </GlowButton>
                  </form>
                </div>
              ) : null}

              {terminalTab === 'assignments' ? (
                <div className="space-y-3">
                  {company.assignments.map((a) => (
                    <div key={a.id} className="rounded-2xl border border-[#39E6D0]/35 bg-[#0B5552] p-3.5 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[10px] font-bold uppercase text-[#39E6D0]">{a.department}</span>
                        <Badge variant={a.status === 'completed' ? 'emerald' : 'amber'}>{a.status}</Badge>
                      </div>
                      <h3 className="mt-1 text-sm font-bold text-[#FFFFFF]">{a.title}</h3>
                      <p className="mt-1 text-[#DDF8F2]">{a.context}</p>
                      <p className="mt-1.5 font-medium text-[#DDF8F2]">Objective: {a.objective}</p>
                      <p className="mt-1 text-[11px] text-[#DDF8F2]">
                        Budget Limit: ₹{Number(a.budget_limit_inr).toLocaleString('en-IN')} · Reward: +{a.reward_xp} XP
                      </p>
                      {a.result_summary ? (
                        <p className="mt-1.5 rounded-lg bg-[#087F80]/15 p-2 text-[11px] text-[#A7F3D0]">
                          {a.result_summary}
                        </p>
                      ) : (
                        <button
                          type="button"
                          onClick={() => {
                            if (a.employee_id) setSelectedEmployeeId(a.employee_id);
                            setTerminalTab('messages');
                          }}
                          className="mt-2 inline-flex items-center gap-1 rounded-lg border border-[#39E6D0]/40 bg-[#087F80]/10 px-2.5 py-1 text-[11px] font-semibold text-[#A7F3D0]"
                        >
                          <MessageSquare className="h-3 w-3" />
                          <span>Discuss &amp; Decide with Manager</span>
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              ) : null}

              {terminalTab === 'team' ? (
                <div className="space-y-4">
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      hireMutation.mutate();
                    }}
                    className="space-y-2 rounded-2xl border border-[#39E6D0]/30 bg-[#087F80]/5 p-3 text-xs"
                  >
                    <p className="flex items-center gap-1.5 font-bold text-[#FFFFFF]">
                      <UserPlus className="h-3.5 w-3.5 text-[#39E6D0]" />
                      <span>Hire New Department Employee</span>
                    </p>
                    <div className="grid grid-cols-2 gap-2">
                      <input
                        value={hireName}
                        onChange={(e) => setHireName(e.target.value)}
                        placeholder="Full Name (e.g. Kabir Sen)"
                        required
                        className="rounded-lg border border-[#39E6D0]/40 bg-[#073B3A]/92 px-2.5 py-1.5 text-xs text-[#FFFFFF]"
                      />
                      <input
                        value={hireRole}
                        onChange={(e) => setHireRole(e.target.value)}
                        placeholder="Role (e.g. Growth Analyst)"
                        required
                        className="rounded-lg border border-[#39E6D0]/40 bg-[#073B3A]/92 px-2.5 py-1.5 text-xs text-[#FFFFFF]"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <select
                        value={hireDept}
                        onChange={(e) => setHireDept(e.target.value as typeof hireDept)}
                        className="rounded-lg border border-[#39E6D0]/40 bg-[#073B3A]/92 px-2.5 py-1.5 text-xs text-[#FFFFFF]"
                      >
                        <option value="Marketing">Marketing</option>
                        <option value="Finance">Finance</option>
                        <option value="Sales">Sales</option>
                        <option value="Product">Product</option>
                        <option value="Operations">Operations</option>
                        <option value="HR">HR</option>
                        <option value="Support">Support</option>
                      </select>
                      <input
                        type="number"
                        min={15000}
                        max={250000}
                        value={hireSalary}
                        onChange={(e) => setHireSalary(e.target.value)}
                        placeholder="Monthly Salary INR"
                        className="rounded-lg border border-[#39E6D0]/40 bg-[#073B3A]/92 px-2.5 py-1.5 text-xs text-[#FFFFFF]"
                      />
                    </div>
                    {hireMutation.error ? <ErrorBanner error={hireMutation.error} /> : null}
                    <GlowButton
                      type="submit"
                      variant="primary"
                      disabled={hireMutation.isPending}
                      className="w-full justify-center py-1.5 text-xs"
                    >
                      <span>{hireMutation.isPending ? 'Hiring...' : 'Hire into 3D Company'}</span>
                    </GlowButton>
                  </form>

                  <div className="space-y-2">
                    {company.employees.map((emp) => (
                      <div key={emp.id} className="rounded-xl border border-[#39E6D0]/35 bg-[#0B5552] p-2.5 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-[#FFFFFF]">
                            {emp.name} · <span className="text-[#39E6D0]">{emp.role_title}</span>
                          </span>
                          <button
                            type="button"
                            onClick={() => handleOpenEmployeeChat(emp.id)}
                            className="rounded-lg bg-[#0B5552] px-2 py-0.5 text-[10px] font-semibold text-[#FFFFFF] hover:bg-white/20"
                          >
                            Message
                          </button>
                        </div>
                        <p className="mt-0.5 text-[11px] text-[#DDF8F2]">
                          {emp.department} · {emp.work_status.replace(/_/g, ' ')} · Morale {emp.morale}%
                        </p>
                        <p className="mt-0.5 text-[11px] text-[#DDF8F2]">{emp.current_task}</p>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}

              {terminalTab === 'arenas' ? (
                <div className="space-y-3">
                  <div className="rounded-2xl border border-[#39E6D0]/30 bg-[#087F80]/5 p-3 text-xs">
                    <p className="flex items-center gap-1.5 font-bold text-[#DDF8F2]">
                      <Sparkles className="h-3.5 w-3.5" />
                      <span>Evolving Startup Story (Chapter {company.story_chapter} / 5)</span>
                    </p>
                    <div className="mt-2 space-y-1.5">
                      {company.story_chapters.map((ch) => (
                        <div key={ch.chapter_number} className="flex items-start gap-2 text-[11px]">
                          <span className={ch.completed ? 'text-[#39E6D0]' : ch.current ? 'text-[#39E6D0]' : 'text-[#64748B]'}>
                            {ch.completed ? '✓' : ch.current ? '▶' : '○'}
                          </span>
                          <div>
                            <p className="font-semibold text-[#FFFFFF]">{ch.title}</p>
                            <p className="text-[#DDF8F2]">{ch.objective}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-2">
                    {([
                      ['Finance Arena', `/sessions/${company.session_id}/finance`],
                      ['Marketing Arena', `/sessions/${company.session_id}/marketing-arena`],
                      ['Decision Arena', `/sessions/${company.session_id}/decision-arena`],
                      ['Boardroom & Crisis', `/sessions/${company.session_id}/boardroom-crisis`],
                      ['AI Business Mentor', `/sessions/${company.session_id}/mentor`],
                      ['Concept Connector', `/sessions/${company.session_id}/connect-the-dots`],
                      ['Startup Idea Studio', '/startup-studio'],
                      ['Startup Rush (8 Modes)', '/play/startup-rush'],
                      ['Miniature 3D HQ', '/universe'],
                      ['Full 3D Startup City', '/play/city'],
                    ] as const).map(([label, to]) => (
                      <Link
                        key={to}
                        to={to}
                        className="flex items-center justify-between rounded-xl border border-[#39E6D0]/35 bg-[#0B5552] px-3 py-2 text-xs font-semibold text-[#FFFFFF] hover:border-[#39E6D0]/40 hover:bg-[#087F80]/10"
                      >
                        <span>{label}</span>
                        <ArrowRight className="h-3.5 w-3.5 text-[#39E6D0]" />
                      </Link>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          </div>
        ) : null}

        {/* Pause & Quick Navigation Overlay */}
        {paused ? (
          <div className="absolute inset-0 z-30 flex items-center justify-center bg-[#073B3A]/75 backdrop-blur-md">
            <GlassPanel elevated className="w-full max-w-md space-y-4 rounded-3xl p-6 text-center">
              <h2 className="text-2xl font-extrabold text-[#172C2B]">Company Simulation Paused</h2>
              <p className="text-xs font-medium text-[#6F8582]">
                {company.startup_name} · Cash ₹{Number(company.cash_balance).toLocaleString('en-IN')} · Turn{' '}
                {company.turn_number}
              </p>
              <div className="grid gap-2">
                <GlowButton variant="primary" className="w-full justify-center" onClick={() => setPaused(false)}>
                  <Play className="h-4 w-4" />
                  <span>Resume 3D Company HQ</span>
                </GlowButton>
                <Link to="/universe" className="block">
                  <GlowButton variant="secondary" className="w-full justify-center">
                    <Globe2 className="h-4 w-4" />
                    <span>Open Realistic Miniature 3D HQ</span>
                  </GlowButton>
                </Link>
                <Link to="/play/startup-rush" className="block">
                  <GlowButton variant="secondary" className="w-full justify-center">
                    <Gamepad2 className="h-4 w-4" />
                    <span>Play 3D Startup Rush (8 Modes)</span>
                  </GlowButton>
                </Link>
                <Link to="/play/city" className="block">
                  <GlowButton variant="secondary" className="w-full justify-center">
                    <Compass className="h-4 w-4" />
                    <span>Explore Full 3D Startup City</span>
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
