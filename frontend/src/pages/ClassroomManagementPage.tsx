import { ShieldAlert, Users } from 'lucide-react';
import { Badge, GlassPanel, InfoCallout } from '../components/ui/Primitives';

export function ClassroomManagementPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div className="border-b border-white/10 pb-5">
        <Badge variant="amber">
          <Users className="h-3.5 w-3.5" />
          <span>Screen 14 · Planned Backend Capability (Specification)</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#F5F7FF]">Classroom &amp; Cohort Management</h1>
        <p className="mt-1 text-sm text-[#9BA9C2]">
          Planned educator workspace for creating classrooms, inviting learners, assigning journeys/missions, and auditing submissions.
        </p>
      </div>

      <InfoCallout title="No Mock Classrooms or Fake Rosters">
        Classroom management requires dedicated RBAC and cohort enrollment tables in PostgreSQL (Alembic migration planned in Phase 13). Student data access will remain strictly scoped to enrolled cohorts.
      </InfoCallout>

      <div className="grid gap-4 md:grid-cols-2">
        <GlassPanel className="p-6">
          <h2 className="text-base font-bold text-[#F5F7FF]">Planned Classroom Endpoints</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-xs text-[#9BA9C2]">
            <li><code>POST /api/v1/classrooms</code> — Create a classroom with join code &amp; scenario binding</li>
            <li><code>POST /api/v1/classrooms/{'{id}'}/invitations</code> — Invite learners via verified email or join token</li>
            <li><code>POST /api/v1/classrooms/{'{id}'}/assignments</code> — Assign learning journeys &amp; mission due dates</li>
            <li><code>GET /api/v1/classrooms/{'{id}'}/submissions</code> — Review persisted reflections, frameworks &amp; evaluations</li>
          </ul>
        </GlassPanel>

        <GlassPanel className="p-6">
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-[#37D6C0]" />
            <h2 className="text-base font-bold text-[#F5F7FF]">Data Privacy &amp; Governance</h2>
          </div>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-xs text-[#9BA9C2]">
            <li>Explicit learner consent upon joining a classroom via invite token</li>
            <li>Audit logging on educator access to learner reflections and evaluations</li>
            <li>Full compatibility with existing Phase 1–9 learner session ownership rules</li>
          </ul>
        </GlassPanel>
      </div>
    </div>
  );
}
