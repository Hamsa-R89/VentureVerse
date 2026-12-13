import { GraduationCap, ShieldAlert } from 'lucide-react';
import { Badge, GlassPanel, InfoCallout } from '../components/ui/Primitives';

export function EducatorDashboardPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div className="border-b border-white/10 pb-5">
        <Badge variant="amber">
          <GraduationCap className="h-3.5 w-3.5" />
          <span>Screen 13 · Planned Backend Capability (Specification)</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#F5F7FF]">Educator Dashboard</h1>
        <p className="mt-1 text-sm text-[#9BA9C2]">
          This workspace is intentionally presented as a backend requirements specification rather than displaying fabricated student records.
        </p>
      </div>

      <InfoCallout title="Honest Implementation Status">
        The current PostgreSQL schema includes <code>users.role IN (&apos;learner&apos;, &apos;educator&apos;, &apos;admin&apos;)</code>, but educator RBAC endpoints and cohort tables are scheduled for Phase 13 (see <code>docs/NEXT_PHASE_ROADMAP.md</code>). No fake student analytics are rendered here.
      </InfoCallout>

      <div className="grid gap-4 md:grid-cols-2">
        <GlassPanel className="p-6">
          <h2 className="text-base font-bold text-[#F5F7FF]">Required Backend APIs</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-xs text-[#9BA9C2]">
            <li><code>GET /api/v1/educator/cohorts</code> — List cohorts owned by authenticated educator</li>
            <li><code>GET /api/v1/educator/cohorts/{'{cohort_id}'}/analytics</code> — Aggregate mission completion, rubric averages, and at-risk learner flags</li>
            <li><code>GET /api/v1/educator/cohorts/{'{cohort_id}'}/export</code> — CSV/JSON gradebook export</li>
          </ul>
        </GlassPanel>

        <GlassPanel className="p-6">
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-[#F6B94B]" />
            <h2 className="text-base font-bold text-[#F5F7FF]">Required Authorization &amp; Schema</h2>
          </div>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-xs text-[#9BA9C2]">
            <li>FastAPI dependency <code>require_role(&quot;educator&quot;, &quot;admin&quot;)</code> returning <code>403</code> for learners</li>
            <li>New PostgreSQL tables: <code>cohorts</code>, <code>cohort_enrollments</code>, <code>cohort_assignments</code></li>
            <li>Strict cohort-level data isolation preventing educators from reading other institutions&apos; learners</li>
          </ul>
        </GlassPanel>
      </div>
    </div>
  );
}
