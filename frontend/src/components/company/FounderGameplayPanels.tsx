import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  ArrowRight,
  Brain,
  CheckCircle2,
  ClipboardList,
  Handshake,
  Layers,
  ShieldAlert,
  Sparkles,
  Wallet,
} from 'lucide-react';
import {
  companyApi,
  type CompanyState,
  type DepartmentActionResult,
} from '../../api/company';
import { soundEngine } from '../../game/audio/soundEngine';
import { Badge, ErrorBanner, GlowButton } from '../ui/Primitives';

interface SharedPanelProps {
  company: CompanyState;
  onJumpToTabAndRoom: (tab: string, roomId: string) => void;
}

export function JourneyAndBudgetPanel({ company, onJumpToTabAndRoom }: SharedPanelProps) {
  const queryClient = useQueryClient();
  const journeyQuery = useQuery({
    queryKey: ['founder-journey', company.session_id],
    queryFn: () => companyApi.getJourney(company.session_id),
  });

  const [projectName, setProjectName] = useState('Bengaluru Launch Expansion');
  const [mktBudget, setMktBudget] = useState('35000');
  const [opsBudget, setOpsBudget] = useState('30000');
  const [prodBudget, setProdBudget] = useState('20000');
  const [hrBudget, setHrBudget] = useState('15000');
  const [expRevenue, setExpRevenue] = useState('180000');

  const budgetMutation = useMutation({
    mutationFn: () =>
      companyApi.saveProjectBudget({
        session_id: company.session_id,
        project_name: projectName,
        marketing_budget_inr: Number(mktBudget),
        operations_budget_inr: Number(opsBudget),
        product_budget_inr: Number(prodBudget),
        hr_budget_inr: Number(hrBudget),
        expected_revenue_inr: Number(expRevenue),
      }),
    onSuccess: () => {
      soundEngine.play('achievement');
      queryClient.invalidateQueries({ queryKey: ['founder-journey'] });
      queryClient.invalidateQueries({ queryKey: ['company-state'] });
    },
  });

  const advanceMutation = useMutation({
    mutationFn: (stageNum: number) =>
      companyApi.advanceJourneyStage({
        session_id: company.session_id,
        stage_number: stageNum,
        note: `Completed Stage ${stageNum} inside 3D Company HQ.`,
      }),
    onSuccess: () => {
      soundEngine.play('achievement');
      queryClient.invalidateQueries({ queryKey: ['founder-journey'] });
    },
  });

  const journey = journeyQuery.data;
  const totalBudget = Number(mktBudget) + Number(opsBudget) + Number(prodBudget) + Number(hrBudget);

  return (
    <div className="space-y-4 text-xs">
      {journey ? (
        <div className="rounded-2xl border border-[#37D6C0]/35 bg-[#37D6C0]/10 p-3">
          <div className="flex items-center justify-between">
            <span className="font-bold text-[#F5F7FF]">
              Founder Journey: {journey.completed_count} / {journey.total_stages} Stages Done
            </span>
            <Badge variant="teal">Stage {journey.current_stage}</Badge>
          </div>
          <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-white/10">
            <div
              className="h-full rounded-full bg-[#37D6C0] transition-all"
              style={{ width: `${Math.round((journey.completed_count / 15) * 100)}%` }}
            />
          </div>
        </div>
      ) : null}

      {/* Finance Manager Project Budget Builder (Stages 6–7) */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          budgetMutation.mutate();
        }}
        className="space-y-2 rounded-2xl border border-[#39D9A5]/35 bg-[#39D9A5]/5 p-3"
      >
        <p className="flex items-center gap-1.5 font-bold text-[#A7F3D0]">
          <Wallet className="h-3.5 w-3.5" />
          <span>Prepare Project Budget with Finance Manager (Stages 6–7)</span>
        </p>
        <input
          value={projectName}
          onChange={(e) => setProjectName(e.target.value)}
          placeholder="Project Name"
          className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2.5 py-1.5 text-xs text-[#F5F7FF]"
        />
        <div className="grid grid-cols-2 gap-2">
          <label className="space-y-0.5 text-[10px] text-[#9BA9C2]">
            <span>Marketing (₹)</span>
            <input type="number" value={mktBudget} onChange={(e) => setMktBudget(e.target.value)} className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
          </label>
          <label className="space-y-0.5 text-[10px] text-[#9BA9C2]">
            <span>Operations (₹)</span>
            <input type="number" value={opsBudget} onChange={(e) => setOpsBudget(e.target.value)} className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
          </label>
          <label className="space-y-0.5 text-[10px] text-[#9BA9C2]">
            <span>Product (₹)</span>
            <input type="number" value={prodBudget} onChange={(e) => setProdBudget(e.target.value)} className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
          </label>
          <label className="space-y-0.5 text-[10px] text-[#9BA9C2]">
            <span>Team / HR (₹)</span>
            <input type="number" value={hrBudget} onChange={(e) => setHrBudget(e.target.value)} className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
          </label>
        </div>
        <label className="block space-y-0.5 text-[10px] text-[#9BA9C2]">
          <span>Expected Revenue (₹)</span>
          <input type="number" value={expRevenue} onChange={(e) => setExpRevenue(e.target.value)} className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
        </label>
        <p className="text-[11px] text-[#CBD5E1]">
          Total Spend: <strong>₹{totalBudget.toLocaleString('en-IN')}</strong> · Bank Cash: ₹
          {Number(company.cash_balance).toLocaleString('en-IN')}
        </p>
        {budgetMutation.error ? <ErrorBanner error={budgetMutation.error} /> : null}
        <GlowButton type="submit" variant="primary" disabled={budgetMutation.isPending} className="w-full justify-center py-1.5 text-xs">
          <span>{budgetMutation.isPending ? 'Validating Budget...' : 'Save & Validate Project Budget'}</span>
        </GlowButton>
      </form>

      {/* 15 Stages List */}
      <div className="space-y-2">
        {journey?.stages.map((s) => (
          <div
            key={s.stage_number}
            className={`rounded-xl border p-2.5 ${
              s.completed
                ? 'border-[#39D9A5]/35 bg-[#39D9A5]/10'
                : s.current
                  ? 'border-[#F6C453]/50 bg-[#F6C453]/10'
                  : 'border-white/10 bg-white/5'
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-bold text-[#F5F7FF]">
                {s.completed ? '✓ ' : `${s.stage_number}. `}
                {s.title}
              </span>
              {!s.completed ? (
                <div className="flex gap-1">
                  <button
                    type="button"
                    onClick={() => onJumpToTabAndRoom(s.target_tab, s.target_room)}
                    className="rounded-lg bg-[#37D6C0]/20 px-2 py-0.5 text-[10px] font-bold text-[#A7F3D0] hover:bg-[#37D6C0]/30"
                  >
                    Go
                  </button>
                  {s.stage_number === 15 ? (
                    <button
                      type="button"
                      onClick={() => advanceMutation.mutate(15)}
                      className="rounded-lg bg-[#8B7CFF]/25 px-2 py-0.5 text-[10px] font-bold text-[#E9D5FF]"
                    >
                      Complete
                    </button>
                  ) : null}
                </div>
              ) : null}
            </div>
            <p className="mt-1 text-[11px] text-[#CBD5E1]">{s.simple_goal}</p>
            <p className="mt-0.5 text-[10px] text-[#9BA9C2]">Why: {s.why_it_matters}</p>
            {s.outcome_note ? (
              <p className="mt-1 text-[10px] font-semibold text-[#A7F3D0]">Outcome: {s.outcome_note}</p>
            ) : null}
          </div>
        ))}
      </div>
    </div>
  );
}

export function DelegationPanel({ company }: { company: CompanyState }) {
  const queryClient = useQueryClient();
  const delegationsQuery = useQuery({
    queryKey: ['company-delegations', company.session_id],
    queryFn: () => companyApi.listDelegations(company.session_id),
  });

  const defaultEmp = company.employees.find((e) => e.department === 'Operations') ?? company.employees[0];
  const [employeeId, setEmployeeId] = useState(defaultEmp?.id ?? '');
  const [title, setTitle] = useState('Optimize Peak-Hour Delivery Routes');
  const [instructions, setInstructions] = useState('Cut average delivery time by 15% before peak weekend orders.');
  const [priority, setPriority] = useState<'low' | 'medium' | 'high'>('high');
  const [dueTurn, setDueTurn] = useState(String(company.turn_number + 1));

  const selectedEmp = company.employees.find((e) => e.id === employeeId) ?? defaultEmp;

  const createMutation = useMutation({
    mutationFn: () =>
      companyApi.createDelegation({
        session_id: company.session_id,
        employee_id: selectedEmp!.id,
        department: selectedEmp!.department,
        title,
        instructions,
        priority,
        due_turn: Number(dueTurn),
      }),
    onSuccess: () => {
      soundEngine.play('interact');
      queryClient.invalidateQueries({ queryKey: ['company-delegations'] });
      queryClient.invalidateQueries({ queryKey: ['company-state'] });
      queryClient.invalidateQueries({ queryKey: ['founder-journey'] });
    },
  });

  const advanceMutation = useMutation({
    mutationFn: ({ id, action }: { id: string; action: 'progress' | 'complete' | 'mark_late_failed' }) =>
      companyApi.advanceDelegation(id, { action }),
    onSuccess: () => {
      soundEngine.play('achievement');
      queryClient.invalidateQueries({ queryKey: ['company-delegations'] });
      queryClient.invalidateQueries({ queryKey: ['company-state'] });
    },
  });

  return (
    <div className="space-y-4 text-xs">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (selectedEmp) createMutation.mutate();
        }}
        className="space-y-2 rounded-2xl border border-[#38BDF8]/35 bg-[#38BDF8]/5 p-3"
      >
        <p className="flex items-center gap-1.5 font-bold text-[#BAE6FD]">
          <ClipboardList className="h-3.5 w-3.5" />
          <span>Delegate Real Work to an Employee (Stage 5)</span>
        </p>
        <select
          value={selectedEmp?.id ?? ''}
          onChange={(e) => setEmployeeId(e.target.value)}
          className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2.5 py-1.5 text-xs text-[#F5F7FF]"
        >
          {company.employees.map((emp) => (
            <option key={emp.id} value={emp.id}>
              {emp.name} — {emp.role_title} ({emp.department})
            </option>
          ))}
        </select>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Task title"
          className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2.5 py-1.5 text-xs text-[#F5F7FF]"
        />
        <textarea
          rows={2}
          value={instructions}
          onChange={(e) => setInstructions(e.target.value)}
          placeholder="Clear instructions for the employee..."
          className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2.5 py-1.5 text-xs text-[#F5F7FF]"
        />
        <div className="grid grid-cols-2 gap-2">
          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value as 'low' | 'medium' | 'high')}
            className="rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]"
          >
            <option value="low">Low Priority</option>
            <option value="medium">Medium Priority</option>
            <option value="high">High Priority</option>
          </select>
          <input
            type="number"
            min={company.turn_number}
            value={dueTurn}
            onChange={(e) => setDueTurn(e.target.value)}
            placeholder="Due Turn"
            className="rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]"
          />
        </div>
        {createMutation.error ? <ErrorBanner error={createMutation.error} /> : null}
        <GlowButton type="submit" variant="primary" disabled={createMutation.isPending} className="w-full justify-center py-1.5 text-xs">
          <span>{createMutation.isPending ? 'Assigning...' : 'Assign Task to Employee'}</span>
        </GlowButton>
      </form>

      {/* Delegated Tasks List */}
      <div className="space-y-2">
        {(delegationsQuery.data ?? []).map((t) => (
          <div key={t.id} className="rounded-xl border border-white/10 bg-white/5 p-3">
            <div className="flex items-center justify-between gap-2">
              <span className="font-bold text-[#F5F7FF]">{t.title}</span>
              <Badge variant={t.status === 'completed' ? 'emerald' : t.status === 'late' || t.status === 'failed' ? 'rose' : 'amber'}>
                {t.status} ({t.progress_percent}%)
              </Badge>
            </div>
            <p className="mt-0.5 text-[11px] text-[#37D6C0]">
              Assigned to: {t.employee_name} ({t.department}) · Due Turn {t.due_turn}
            </p>
            <p className="mt-1 text-[11px] text-[#CBD5E1]">{t.employee_response}</p>
            {t.outcome_summary ? (
              <p className="mt-1 rounded-lg bg-[#10B981]/15 p-2 text-[11px] text-[#A7F3D0]">{t.outcome_summary}</p>
            ) : (
              <div className="mt-2 flex gap-1.5">
                <button
                  type="button"
                  onClick={() => advanceMutation.mutate({ id: t.id, action: 'complete' })}
                  className="rounded-lg bg-[#39D9A5]/20 px-2.5 py-1 text-[11px] font-bold text-[#A7F3D0] hover:bg-[#39D9A5]/30"
                >
                  Approve &amp; Complete
                </button>
                <button
                  type="button"
                  onClick={() => advanceMutation.mutate({ id: t.id, action: 'mark_late_failed' })}
                  className="rounded-lg bg-[#FF647C]/20 px-2.5 py-1 text-[11px] font-bold text-[#FDA4AF] hover:bg-[#FF647C]/30"
                >
                  Simulate Missed Deadline
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export function BoardroomPanel({ company }: { company: CompanyState }) {
  const queryClient = useQueryClient();
  const meetingQuery = useQuery({
    queryKey: ['boardroom-meeting', company.session_id],
    queryFn: () => companyApi.getBoardroomMeeting(company.session_id),
  });

  const [proposal, setProposal] = useState(
    'Expand Bengaluru customer acquisition and delivery speed while protecting cash reserves.',
  );
  const [budget, setBudget] = useState('100000');
  const [expectedRev, setExpectedRev] = useState('185000');
  const [fundingReq, setFundingReq] = useState('150000');
  const [equity, setEquity] = useState('8');
  const [ansCustomers, setAnsCustomers] = useState('Targeted social ads and corporate lunch partnerships.');
  const [ansProfit, setAnsProfit] = useState('Repeat weekly orders give strong margin above acquisition cost.');
  const [ansRisk, setAnsRisk] = useState('Keep ₹3L+ cash reserve and trim non-salary overhead if sales slow.');

  const respondMutation = useMutation({
    mutationFn: (meetingId: string) =>
      companyApi.respondBoardroom(meetingId, {
        project_proposal_summary: proposal,
        proposed_budget_inr: Number(budget),
        expected_revenue_inr: Number(expectedRev),
        funding_requested_inr: Number(fundingReq),
        equity_offered_percent: Number(equity),
        answers: {
          q_customers: ansCustomers,
          q_profit: ansProfit,
          q_risk: ansRisk,
        },
      }),
    onSuccess: () => {
      soundEngine.play('interact');
      queryClient.invalidateQueries({ queryKey: ['boardroom-meeting'] });
      queryClient.invalidateQueries({ queryKey: ['founder-journey'] });
    },
  });

  const finalizeMutation = useMutation({
    mutationFn: ({ id, decision }: { id: string; decision: 'approve_with_investment' | 'self_fund_lean' | 'defer' }) =>
      companyApi.finalizeBoardroom(id, { decision }),
    onSuccess: () => {
      soundEngine.play('achievement');
      queryClient.invalidateQueries({ queryKey: ['boardroom-meeting'] });
      queryClient.invalidateQueries({ queryKey: ['company-state'] });
      queryClient.invalidateQueries({ queryKey: ['founder-journey'] });
    },
  });

  const m = meetingQuery.data;
  if (!m) return <p className="text-xs text-[#9BA9C2]">Loading Boardroom invitation...</p>;

  return (
    <div className="space-y-3 text-xs">
      <div className="rounded-2xl border border-[#F6C453]/40 bg-[#F6C453]/10 p-3">
        <div className="flex items-center justify-between gap-2">
          <span className="flex items-center gap-1.5 font-bold text-[#FDE68A]">
            <Handshake className="h-4 w-4" />
            <span>{m.title}</span>
          </span>
          <Badge variant="amber">{m.status}</Badge>
        </div>
        <p className="mt-1 text-[11px] text-[#F5F7FF]">
          Stakeholder: <strong>{m.stakeholder_name}</strong> ({m.stakeholder_role})
        </p>
      </div>

      {m.simulation_impact_json ? (
        <div className="rounded-2xl border border-[#39D9A5]/45 bg-[#10B981]/15 p-3 text-[#ECFDF5]">
          <p className="flex items-center gap-1.5 font-bold">
            <CheckCircle2 className="h-4 w-4 text-[#39D9A5]" />
            <span>Boardroom Decision Executed!</span>
          </p>
          <p className="mt-1">{m.simulation_impact_json.summary}</p>
        </div>
      ) : (
        <>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              respondMutation.mutate(m.id);
            }}
            className="space-y-2 rounded-2xl border border-white/10 bg-white/5 p-3"
          >
            <p className="font-bold text-[#F5F7FF]">1. Present Project Proposal, Budget &amp; Answer Questions</p>
            <textarea
              rows={2}
              value={proposal}
              onChange={(e) => setProposal(e.target.value)}
              className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2.5 py-1.5 text-xs text-[#F5F7FF]"
            />
            <div className="grid grid-cols-2 gap-2">
              <label className="text-[10px] text-[#9BA9C2]">
                <span>Budget (₹)</span>
                <input type="number" value={budget} onChange={(e) => setBudget(e.target.value)} className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
              </label>
              <label className="text-[10px] text-[#9BA9C2]">
                <span>Expected Revenue (₹)</span>
                <input type="number" value={expectedRev} onChange={(e) => setExpectedRev(e.target.value)} className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
              </label>
              <label className="text-[10px] text-[#9BA9C2]">
                <span>Funding Requested (₹)</span>
                <input type="number" value={fundingReq} onChange={(e) => setFundingReq(e.target.value)} className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
              </label>
              <label className="text-[10px] text-[#9BA9C2]">
                <span>Equity Offered (%)</span>
                <input type="number" value={equity} onChange={(e) => setEquity(e.target.value)} className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
              </label>
            </div>
            <div className="space-y-1.5 pt-1">
              <p className="text-[11px] font-semibold text-[#FDE68A]">Stakeholder Questions:</p>
              <input value={ansCustomers} onChange={(e) => setAnsCustomers(e.target.value)} placeholder="How will you acquire customers?" className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
              <input value={ansProfit} onChange={(e) => setAnsProfit(e.target.value)} placeholder="Why will revenue beat budget?" className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
              <input value={ansRisk} onChange={(e) => setAnsRisk(e.target.value)} placeholder="Backup plan if sales slow?" className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2 py-1 text-xs text-[#F5F7FF]" />
            </div>
            {respondMutation.error ? <ErrorBanner error={respondMutation.error} /> : null}
            <GlowButton type="submit" variant="primary" disabled={respondMutation.isPending} className="w-full justify-center py-1.5 text-xs">
              <span>{respondMutation.isPending ? 'Negotiating...' : 'Present & Negotiate Terms'}</span>
            </GlowButton>
          </form>

          {m.negotiated_terms_json?.stakeholder_verdict ? (
            <div className="space-y-2 rounded-2xl border border-[#37D6C0]/40 bg-[#37D6C0]/10 p-3">
              <p className="font-bold text-[#A7F3D0]">
                2. Investor Offer (Confidence {m.negotiated_terms_json.confidence_score}/100 · ROI {m.negotiated_terms_json.roi_ratio})
              </p>
              <p className="text-[#F5F7FF]">{String(m.negotiated_terms_json.stakeholder_verdict)}</p>
              <div className="grid grid-cols-2 gap-2 pt-1">
                <GlowButton
                  variant="primary"
                  className="justify-center py-1.5 text-xs"
                  disabled={finalizeMutation.isPending}
                  onClick={() => finalizeMutation.mutate({ id: m.id, decision: 'approve_with_investment' })}
                >
                  <span>Accept Investment</span>
                </GlowButton>
                <GlowButton
                  variant="secondary"
                  className="justify-center py-1.5 text-xs"
                  disabled={finalizeMutation.isPending}
                  onClick={() => finalizeMutation.mutate({ id: m.id, decision: 'self_fund_lean' })}
                >
                  <span>Self-Fund Lean</span>
                </GlowButton>
              </div>
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}

export function MultiDeptCrisisPanel({ company }: { company: CompanyState }) {
  const queryClient = useQueryClient();
  const [selectedDepts, setSelectedDepts] = useState<string[]>(['Operations', 'Marketing']);
  const [planSummary, setPlanSummary] = useState(
    'Activate backup suppliers immediately and notify affected customers with loyalty vouchers.',
  );

  const evalMutation = useMutation({
    mutationFn: () => companyApi.evaluateCrisis(company.session_id),
    onSuccess: () => {
      soundEngine.play('event');
      queryClient.invalidateQueries({ queryKey: ['company-state'] });
    },
  });

  const resolveMutation = useMutation({
    mutationFn: (crisisId: string) =>
      companyApi.resolveCrisis(crisisId, {
        selected_departments: selectedDepts,
        delegate_to_managers: true,
        founder_plan_summary: planSummary,
      }),
    onSuccess: () => {
      soundEngine.play('achievement');
      queryClient.invalidateQueries({ queryKey: ['company-state'] });
      queryClient.invalidateQueries({ queryKey: ['founder-journey'] });
      queryClient.invalidateQueries({ queryKey: ['company-delegations'] });
    },
  });

  const crisis = resolveMutation.data ?? evalMutation.data;

  function toggleDept(dept: string) {
    setSelectedDepts((prev) => (prev.includes(dept) ? prev.filter((d) => d !== dept) : [...prev, dept]));
  }

  return (
    <div className="space-y-3 text-xs">
      <div className="rounded-2xl border border-[#FF647C]/40 bg-[#FF647C]/10 p-3">
        <p className="flex items-center gap-1.5 font-bold text-[#FDA4AF]">
          <ShieldAlert className="h-4 w-4" />
          <span>Multi-Department Crisis Command (Stage 14)</span>
        </p>
        <p className="mt-1 text-[11px] text-[#E2E8F0]">
          Scan live company metrics to detect a real business emergency and coordinate Finance, Operations, Marketing,
          Sales, Product, and HR together.
        </p>
        <GlowButton
          variant="primary"
          className="mt-2 w-full justify-center py-1.5 text-xs"
          disabled={evalMutation.isPending}
          onClick={() => evalMutation.mutate()}
        >
          <AlertTriangle className="h-3.5 w-3.5" />
          <span>{evalMutation.isPending ? 'Scanning Live Metrics...' : 'Evaluate / Open Active Crisis'}</span>
        </GlowButton>
      </div>

      {crisis ? (
        <div className="space-y-2.5 rounded-2xl border border-white/15 bg-white/5 p-3">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-bold text-[#F5F7FF]">{crisis.title}</h3>
            <Badge variant={crisis.status === 'resolved' ? 'emerald' : 'rose'}>{crisis.status}</Badge>
          </div>
          <p className="text-[#CBD5E1]">{crisis.description}</p>

          {crisis.status === 'resolved' && crisis.final_outcome_json ? (
            <div className="rounded-xl border border-[#39D9A5]/45 bg-[#10B981]/15 p-2.5 text-[#ECFDF5]">
              <p className="font-bold">Crisis Resolved &amp; Persisted!</p>
              <p className="mt-0.5">
                Coordinated: {((crisis.final_outcome_json.departments_coordinated as string[]) ?? []).join(', ')} ·
                Cost: ₹{Number(crisis.final_outcome_json.total_cost_inr ?? 0).toLocaleString('en-IN')} · Cash After: ₹
                {Number(crisis.final_outcome_json.cash_after ?? 0).toLocaleString('en-IN')}
              </p>
            </div>
          ) : (
            <>
              <p className="font-semibold text-[#FDE68A]">Select at least 2 department actions to coordinate:</p>
              <div className="space-y-1.5">
                {crisis.department_contributions_json.map((c) => {
                  const active = selectedDepts.includes(c.department);
                  return (
                    <button
                      key={c.department}
                      type="button"
                      onClick={() => toggleDept(c.department)}
                      className={`w-full rounded-xl border p-2 text-left transition ${
                        active
                          ? 'border-[#37D6C0] bg-[#37D6C0]/15 text-[#F5F7FF]'
                          : 'border-white/10 bg-[#070D1F]/70 text-[#9BA9C2]'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-[#F5F7FF]">
                          {active ? '✓ ' : ''}
                          {c.department} ({c.manager})
                        </span>
                        <span className="text-[10px] font-bold text-[#F6C453]">₹{Number(c.cost_inr).toLocaleString('en-IN')}</span>
                      </div>
                      <p className="mt-0.5 text-[11px]">{c.proposal}</p>
                      <p className="text-[10px] text-[#39D9A5]">{c.impact}</p>
                    </button>
                  );
                })}
              </div>

              <textarea
                rows={2}
                value={planSummary}
                onChange={(e) => setPlanSummary(e.target.value)}
                className="w-full rounded-lg border border-white/15 bg-[#070D1F] px-2.5 py-1.5 text-xs text-[#F5F7FF]"
              />
              {resolveMutation.error ? <ErrorBanner error={resolveMutation.error} /> : null}
              <GlowButton
                variant="primary"
                className="w-full justify-center py-1.5 text-xs"
                disabled={resolveMutation.isPending || selectedDepts.length < 2}
                onClick={() => resolveMutation.mutate(crisis.id)}
              >
                <span>
                  {resolveMutation.isPending
                    ? 'Executing Multi-Department Plan...'
                    : `Confirm Crisis Response (${selectedDepts.length} Depts)`}
                </span>
              </GlowButton>
            </>
          )}
        </div>
      ) : null}
    </div>
  );
}

const DEPT_WORKFLOWS: Array<{
  department: 'Finance' | 'Marketing' | 'Sales' | 'Product' | 'Operations' | 'HR' | 'Support';
  actionKey: string;
  title: string;
  budget: number;
  desc: string;
}> = [
  { department: 'Finance', actionKey: 'vendor_expense_audit', title: 'Audit & Cut Vendor Waste', budget: 5000, desc: 'Saves ₹12,000 in duplicate overhead fees (net +₹7,000 cash).' },
  { department: 'Marketing', actionKey: 'local_acquisition_sprint', title: 'Launch Local Customer Sprint', budget: 20000, desc: 'Acquires +40 new customers and lifts brand awareness.' },
  { department: 'Sales', actionKey: 'close_corporate_accounts', title: 'Close Corporate Lunch Deals', budget: 8000, desc: 'Brings +₹32,000 revenue and +22 paying customers.' },
  { department: 'Product', actionKey: 'checkout_quality_fix', title: 'Ship App Speed & Quality Fix', budget: 15000, desc: 'Boosts customer satisfaction +5% and reputation +3%.' },
  { department: 'Operations', actionKey: 'upgrade_supplier_sla', title: 'Upgrade Delivery & Suppliers', budget: 18000, desc: 'Adds +75 orders/turn capacity and +3% satisfaction.' },
  { department: 'HR', actionKey: 'team_morale_coaching', title: 'Resolve Team Workload & Coaching', budget: 10000, desc: 'Boosts team morale +6% and lowers burnout.' },
  { department: 'Support', actionKey: 'clear_customer_escalations', title: 'Clear Support Escalations', budget: 6000, desc: 'Lifts customer satisfaction +6% and trust +2.5%.' },
];

export function DepartmentsWorkPanel({ company }: { company: CompanyState }) {
  const queryClient = useQueryClient();
  const [lastResult, setLastResult] = useState<DepartmentActionResult | null>(null);

  const actionMutation = useMutation({
    mutationFn: (w: (typeof DEPT_WORKFLOWS)[number]) =>
      companyApi.executeDepartmentAction({
        session_id: company.session_id,
        department: w.department,
        action_key: w.actionKey,
        budget_inr: w.budget,
      }),
    onSuccess: (res) => {
      setLastResult(res);
      soundEngine.play('achievement');
      queryClient.invalidateQueries({ queryKey: ['company-state'] });
      queryClient.invalidateQueries({ queryKey: ['founder-journey'] });
    },
  });

  return (
    <div className="space-y-3 text-xs">
      {lastResult ? (
        <div className="rounded-2xl border border-[#39D9A5]/45 bg-[#10B981]/15 p-3 text-[#ECFDF5]">
          <p className="font-bold">
            {lastResult.department} Action Complete (+{lastResult.xp_awarded} XP)
          </p>
          <p className="mt-0.5">{lastResult.summary}</p>
          <p className="mt-1 text-[11px] text-[#A7F3D0]">Lesson: {lastResult.lesson_learned}</p>
        </div>
      ) : null}

      {actionMutation.error ? <ErrorBanner error={actionMutation.error} /> : null}

      <div className="space-y-2">
        {DEPT_WORKFLOWS.map((w) => (
          <div key={w.department} className="rounded-xl border border-white/10 bg-white/5 p-2.5">
            <div className="flex items-center justify-between gap-2">
              <span className="font-bold text-[#F5F7FF]">
                {w.department}: {w.title}
              </span>
              <span className="text-[10px] font-bold text-[#F6C453]">₹{w.budget.toLocaleString('en-IN')}</span>
            </div>
            <p className="mt-0.5 text-[11px] text-[#9BA9C2]">{w.desc}</p>
            <button
              type="button"
              disabled={actionMutation.isPending}
              onClick={() => actionMutation.mutate(w)}
              className="mt-2 rounded-lg border border-[#37D6C0]/40 bg-[#37D6C0]/15 px-2.5 py-1 text-[11px] font-bold text-[#A7F3D0] hover:bg-[#37D6C0]/25"
            >
              Execute {w.department} Work
            </button>
          </div>
        ))}
      </div>

      {/* Preserve & Integrate ALL Existing AI Assistants & Frameworks */}
      <div className="rounded-2xl border border-[#8B7CFF]/35 bg-[#8B7CFF]/10 p-3">
        <p className="mb-2 flex items-center gap-1.5 font-bold text-[#E9D5FF]">
          <Brain className="h-3.5 w-3.5" />
          <span>Existing AI Assistants, Advisors &amp; Frameworks</span>
        </p>
        <div className="grid grid-cols-2 gap-1.5">
          {([
            ['Business Mentor AI', `/sessions/${company.session_id}/mentor`],
            ['AI Mentor Hall', `/sessions/${company.session_id}/personas`],
            ['6 Specialist Advisors', `/sessions/${company.session_id}/advisors`],
            ['Concept Connector', `/sessions/${company.session_id}/connect-the-dots`],
            ['SWOT & Frameworks', `/sessions/${company.session_id}/frameworks`],
            ['Reflections & Eval', `/sessions/${company.session_id}/reflections`],
          ] as const).map(([label, to]) => (
            <Link
              key={to}
              to={to}
              className="flex items-center justify-between rounded-lg border border-white/10 bg-[#070D1F]/70 px-2.5 py-1.5 text-[11px] font-semibold text-[#F5F7FF] hover:border-[#8B7CFF]/50"
            >
              <span className="flex items-center gap-1">
                <Sparkles className="h-3 w-3 text-[#A78BFA]" />
                {label}
              </span>
              <ArrowRight className="h-3 w-3 text-[#9BA9C2]" />
            </Link>
          ))}
        </div>
      </div>

      <div className="rounded-2xl border border-white/10 bg-white/5 p-3">
        <p className="mb-1.5 flex items-center gap-1.5 font-bold text-[#F5F7FF]">
          <Layers className="h-3.5 w-3.5 text-[#37D6C0]" />
          <span>Full Dedicated Arenas</span>
        </p>
        <div className="grid grid-cols-2 gap-1.5">
          {([
            ['Finance Control', `/sessions/${company.session_id}/finance`],
            ['Marketing Arena', `/sessions/${company.session_id}/marketing-arena`],
            ['Decision Arena', `/sessions/${company.session_id}/decision-arena`],
            ['Boardroom Crisis', `/sessions/${company.session_id}/boardroom-crisis`],
          ] as const).map(([label, to]) => (
            <Link
              key={to}
              to={to}
              className="flex items-center justify-between rounded-lg border border-white/10 bg-[#070D1F]/70 px-2.5 py-1.5 text-[11px] font-semibold text-[#F5F7FF] hover:border-[#37D6C0]/50"
            >
              <span>{label}</span>
              <ArrowRight className="h-3 w-3 text-[#37D6C0]" />
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
