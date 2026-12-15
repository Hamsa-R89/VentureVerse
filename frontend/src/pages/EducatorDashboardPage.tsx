import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { BarChart3, GraduationCap, ShieldAlert, Users } from 'lucide-react';
import { Link } from 'react-router-dom';
import { classroomApi } from '../api/classrooms';
import { useAuth } from '../context/AuthContext';
import { Badge, EmptyState, ErrorBanner, GlassPanel, InfoCallout, LoadingBlock } from '../components/ui/Primitives';

export function EducatorDashboardPage() {
  const { user } = useAuth();
  const isEducator = user?.role === 'educator' || user?.role === 'admin';
  const [selectedId, setSelectedId] = useState<string>('');
  const [days, setDays] = useState<number>(30);

  const classroomsQuery = useQuery({
    queryKey: ['classrooms'],
    queryFn: () => classroomApi.list(),
    enabled: isEducator,
  });

  const activeClassroomId = selectedId || classroomsQuery.data?.[0]?.id || '';

  const analyticsQuery = useQuery({
    queryKey: ['classroom-analytics', activeClassroomId, days],
    queryFn: () => classroomApi.getAnalytics(activeClassroomId, days),
    enabled: isEducator && Boolean(activeClassroomId),
  });

  if (!isEducator) {
    return (
      <div className="mx-auto max-w-4xl space-y-6">
        <div className="border-b border-[#C9E4DE] pb-5">
          <Badge variant="amber">
            <ShieldAlert className="h-3.5 w-3.5" />
            <span>Educator Role Required</span>
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">Educator Dashboard</h1>
        </div>
        <InfoCallout title="Access Restricted by Role-Based Authorization">
          Your current account role is <code>{user?.role ?? 'learner'}</code>. Educator analytics are restricted to verified <code>educator</code> and <code>admin</code> accounts. To join a classroom as a student, visit <Link to="/classrooms" className="text-[#087F80] underline">Classrooms</Link>.
        </InfoCallout>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-[#C9E4DE] pb-5">
        <div>
          <Badge variant="teal">
            <GraduationCap className="h-3.5 w-3.5" />
            <span>Educator Analytics · Live PostgreSQL Data</span>
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">Educator Dashboard</h1>
          <p className="mt-1 text-sm text-[#6F8582]">
            Monitor enrolled student sessions, mission completions, simulation decisions, and rubric evaluations across your classrooms.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {classroomsQuery.data && classroomsQuery.data.length > 0 && (
            <select
              aria-label="Select classroom"
              value={activeClassroomId}
              onChange={(e) => setSelectedId(e.target.value)}
              className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs text-[#172C2B]"
            >
              {classroomsQuery.data.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.join_code})
                </option>
              ))}
            </select>
          )}
          <select
            aria-label="Time window"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs text-[#172C2B]"
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
          </select>
        </div>
      </div>

      {classroomsQuery.isLoading && <LoadingBlock label="Loading educator classrooms..." />}
      {classroomsQuery.isError && <ErrorBanner error={classroomsQuery.error} />}

      {classroomsQuery.data && classroomsQuery.data.length === 0 && (
        <EmptyState
          title="No classrooms created yet"
          description="Create your first classroom in Classroom Management to invite students, assign missions, and track live performance."
          action={
            <Link
              to="/classrooms"
              className="inline-flex items-center gap-2 rounded-xl bg-[#087F80] px-4 py-2 text-xs font-semibold text-[#073B3A] font-bold hover:bg-[#7A68F5]"
            >
              <Users className="h-4 w-4" />
              Open Classroom Management
            </Link>
          }
        />
      )}

      {analyticsQuery.isLoading && <LoadingBlock label="Computing real-time cohort analytics..." />}
      {analyticsQuery.isError && <ErrorBanner error={analyticsQuery.error} />}

      {analyticsQuery.data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <GlassPanel className="p-5">
              <p className="text-xs text-[#6F8582]">Approved Students</p>
              <p className="mt-2 text-2xl font-bold text-[#172C2B]">{analyticsQuery.data.approved_students}</p>
              <p className="mt-1 text-xs text-[#6F8582]">{analyticsQuery.data.pending_students} pending / invited</p>
            </GlassPanel>
            <GlassPanel className="p-5">
              <p className="text-xs text-[#6F8582]">Simulation Sessions</p>
              <p className="mt-2 text-2xl font-bold text-[#087F80]">{analyticsQuery.data.total_sessions}</p>
              <p className="mt-1 text-xs text-[#6F8582]">{analyticsQuery.data.completed_sessions} completed</p>
            </GlassPanel>
            <GlassPanel className="p-5">
              <p className="text-xs text-[#6F8582]">Decisions &amp; Missions</p>
              <p className="mt-2 text-2xl font-bold text-[#087F80]">{analyticsQuery.data.total_decisions}</p>
              <p className="mt-1 text-xs text-[#6F8582]">{analyticsQuery.data.total_missions_completed} missions completed</p>
            </GlassPanel>
            <GlassPanel className="p-5">
              <p className="text-xs text-[#6F8582]">Avg Rubric Score</p>
              <p className="mt-2 text-2xl font-bold text-[#087F80]">
                {analyticsQuery.data.average_rubric_score ? `${analyticsQuery.data.average_rubric_score} / 100` : 'No evals yet'}
              </p>
              <p className="mt-1 text-xs text-[#6F8582]">
                {analyticsQuery.data.assignments_count} assignments · {analyticsQuery.data.total_submissions} submissions
              </p>
            </GlassPanel>
          </div>

          <GlassPanel className="p-6">
            <div className="mb-4 flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-[#087F80]" />
              <h2 className="text-base font-bold text-[#172C2B]">Enrolled Student Performance</h2>
            </div>
            {analyticsQuery.data.students.length === 0 ? (
              <p className="text-sm text-[#6F8582]">No approved students enrolled in this classroom yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#C9E4DE] text-[#6F8582]">
                    <tr>
                      <th className="py-2 pr-4">Student</th>
                      <th className="py-2 pr-4">Sessions</th>
                      <th className="py-2 pr-4">Missions Done</th>
                      <th className="py-2 pr-4">Decisions</th>
                      <th className="py-2 pr-4">Submissions</th>
                      <th className="py-2 pr-4">Latest Cash (INR)</th>
                      <th className="py-2">Avg Rubric</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5 text-[#172C2B]">
                    {analyticsQuery.data.students.map((s) => (
                      <tr key={s.student_id}>
                        <td className="py-3 pr-4">
                          <div className="font-semibold">{s.student_name}</div>
                          <div className="text-[#6F8582]">{s.student_email}</div>
                        </td>
                        <td className="py-3 pr-4">{s.sessions_count} ({s.completed_sessions} done)</td>
                        <td className="py-3 pr-4">{s.missions_completed}</td>
                        <td className="py-3 pr-4">{s.decisions_count}</td>
                        <td className="py-3 pr-4">{s.assignments_submitted}</td>
                        <td className="py-3 pr-4">{s.latest_cash_balance ? `₹${Number(s.latest_cash_balance).toLocaleString('en-IN')}` : '—'}</td>
                        <td className="py-3">{s.average_rubric_score ?? '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </GlassPanel>
        </>
      )}
    </div>
  );
}
