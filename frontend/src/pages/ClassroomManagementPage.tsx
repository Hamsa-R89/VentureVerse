import { FormEvent, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  CheckCircle2,
  ClipboardList,
  Clock,
  FileCheck2,
  PlusCircle,
  Rocket,
  Send,
  UserPlus,
  Users,
  XCircle,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { classroomApi } from '../api/classrooms';
import { useAuth } from '../context/AuthContext';
import { Badge, ErrorBanner, GlassPanel, InfoCallout, LoadingBlock } from '../components/ui/Primitives';

export function ClassroomManagementPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const isEducator = user?.role === 'educator' || user?.role === 'admin';

  const [selectedClassroomId, setSelectedClassroomId] = useState<string>('');
  const [name, setName] = useState('');
  const [institution, setInstitution] = useState('');
  const [inviteEmail, setInviteEmail] = useState('');
  const [joinCode, setJoinCode] = useState('');
  const [assignmentTitle, setAssignmentTitle] = useState('');
  const [assignmentInstructions, setAssignmentInstructions] = useState('');
  const [submissionDrafts, setSubmissionDrafts] = useState<Record<string, string>>({});
  const [inspectingAssignmentId, setInspectingAssignmentId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const classroomsQuery = useQuery({
    queryKey: ['classrooms'],
    queryFn: () => classroomApi.list(),
  });

  const activeId = selectedClassroomId || classroomsQuery.data?.[0]?.id || '';
  const activeClassroom = classroomsQuery.data?.find((c) => c.id === activeId) ?? null;
  const isApprovedStudent = !isEducator && activeClassroom?.my_membership_status === 'approved';
  const isPendingStudent =
    !isEducator &&
    Boolean(activeClassroom) &&
    activeClassroom?.my_membership_status !== 'approved';

  const membershipsQuery = useQuery({
    queryKey: ['classroom-memberships', activeId],
    queryFn: () => classroomApi.listMemberships(activeId),
    enabled: isEducator && Boolean(activeId),
  });

  // P2 Guard: Never fetch assignments for pending/unapproved learners (prevents 403 retries)
  const assignmentsQuery = useQuery({
    queryKey: ['classroom-assignments', activeId],
    queryFn: () => classroomApi.listAssignments(activeId),
    enabled: Boolean(activeId) && (isEducator || isApprovedStudent),
    retry: false,
  });

  const submissionsQuery = useQuery({
    queryKey: ['assignment-submissions', activeId, inspectingAssignmentId],
    queryFn: () => classroomApi.listSubmissions(activeId, inspectingAssignmentId!),
    enabled: isEducator && Boolean(activeId) && Boolean(inspectingAssignmentId),
    retry: false,
  });

  const createMutation = useMutation({
    mutationFn: () => classroomApi.create({ name, institution: institution || undefined }),
    onSuccess: (created) => {
      setName('');
      setInstitution('');
      setSelectedClassroomId(created.id);
      setFeedback(`Classroom "${created.name}" created with join code ${created.join_code}.`);
      void queryClient.invalidateQueries({ queryKey: ['classrooms'] });
    },
  });

  const joinMutation = useMutation({
    mutationFn: () => classroomApi.joinByCode(joinCode),
    onSuccess: (m) => {
      setJoinCode('');
      setFeedback(`Join request submitted (status: ${m.status}).`);
      void queryClient.invalidateQueries({ queryKey: ['classrooms'] });
    },
  });

  const inviteMutation = useMutation({
    mutationFn: () => classroomApi.inviteStudent(activeId, inviteEmail),
    onSuccess: (m) => {
      setInviteEmail('');
      setFeedback(`Invited ${m.student_email} to the classroom.`);
      void queryClient.invalidateQueries({ queryKey: ['classroom-memberships', activeId] });
    },
  });

  const membershipStatusMutation = useMutation({
    mutationFn: ({ membershipId, status }: { membershipId: string; status: 'approved' | 'revoked' }) =>
      classroomApi.updateMembership(activeId, membershipId, status),
    onSuccess: (updated) => {
      setFeedback(
        updated.status === 'approved'
          ? `Approved ${updated.student_name} (${updated.student_email}) for this classroom.`
          : `Revoked membership for ${updated.student_name} (${updated.student_email}).`,
      );
      void queryClient.invalidateQueries({ queryKey: ['classroom-memberships', activeId] });
      void queryClient.invalidateQueries({ queryKey: ['classrooms'] });
      void queryClient.invalidateQueries({ queryKey: ['classroom-analytics'] });
    },
  });

  const assignmentMutation = useMutation({
    mutationFn: () =>
      classroomApi.createAssignment(activeId, {
        title: assignmentTitle,
        instructions: assignmentInstructions || undefined,
      }),
    onSuccess: (a) => {
      setAssignmentTitle('');
      setAssignmentInstructions('');
      setFeedback(`Assignment "${a.title}" published.`);
      void queryClient.invalidateQueries({ queryKey: ['classroom-assignments', activeId] });
      void queryClient.invalidateQueries({ queryKey: ['classrooms'] });
      void queryClient.invalidateQueries({ queryKey: ['classroom-analytics'] });
    },
  });

  const submitAssignmentMutation = useMutation({
    mutationFn: ({ assignmentId, notes }: { assignmentId: string; notes: string }) =>
      classroomApi.submitAssignment(activeId, assignmentId, { submission_notes: notes }),
    onSuccess: (sub) => {
      setSubmissionDrafts((prev) => ({ ...prev, [sub.assignment_id]: '' }));
      setFeedback('Assignment submitted and persisted to PostgreSQL.');
      void queryClient.invalidateQueries({ queryKey: ['classroom-assignments', activeId] });
      void queryClient.invalidateQueries({ queryKey: ['classroom-analytics'] });
    },
  });

  function handleCreate(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    createMutation.mutate();
  }

  function handleJoin(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    joinMutation.mutate();
  }

  function handleInvite(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    inviteMutation.mutate();
  }

  function handleCreateAssignment(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    assignmentMutation.mutate();
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="border-b border-[#C9E4DE] pb-5">
        <Badge variant="indigo">
          <Users className="h-3.5 w-3.5" />
          <span>{isEducator ? 'Educator Classroom Management' : 'Student Classrooms'}</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">Classroom &amp; Cohort Management</h1>
        <p className="mt-1 text-sm text-[#6F8582]">
          {isEducator
            ? 'Create classrooms, invite learners, approve or revoke memberships, publish scenario assignments, and inspect student submissions.'
            : 'Join your instructor’s classroom using a join code, view published assignments once approved, and submit your work.'}
        </p>
      </div>

      {feedback && (
        <div
          role="status"
          className="rounded-xl border border-[#12B8AE]/45 bg-[#DDF8F2] px-4 py-3 text-xs text-[#087F80]"
        >
          {feedback}
        </div>
      )}

      {createMutation.isError && <ErrorBanner error={createMutation.error} />}
      {joinMutation.isError && <ErrorBanner error={joinMutation.error} />}
      {inviteMutation.isError && <ErrorBanner error={inviteMutation.error} />}
      {membershipStatusMutation.isError && <ErrorBanner error={membershipStatusMutation.error} />}
      {assignmentMutation.isError && <ErrorBanner error={assignmentMutation.error} />}
      {submitAssignmentMutation.isError && <ErrorBanner error={submitAssignmentMutation.error} />}

      {isEducator ? (
        <GlassPanel className="p-6">
          <h2 className="flex items-center gap-2 text-base font-bold text-[#172C2B]">
            <PlusCircle className="h-4 w-4 text-[#087F80]" />
            Create New Classroom
          </h2>
          <form onSubmit={handleCreate} className="mt-4 grid gap-3 sm:grid-cols-3">
            <input
              required
              minLength={2}
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Classroom name (e.g. MBA Cohort A)"
              className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs text-[#172C2B]"
            />
            <input
              value={institution}
              onChange={(e) => setInstitution(e.target.value)}
              placeholder="Institution (optional)"
              className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs text-[#172C2B]"
            />
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="rounded-xl bg-[#087F80] px-4 py-2 text-xs font-semibold text-[#073B3A] font-bold hover:bg-[#7A68F5] disabled:opacity-50"
            >
              {createMutation.isPending ? 'Creating...' : 'Create Classroom'}
            </button>
          </form>
        </GlassPanel>
      ) : (
        <GlassPanel className="p-6">
          <h2 className="text-base font-bold text-[#172C2B]">Join a Classroom</h2>
          <form onSubmit={handleJoin} className="mt-4 flex flex-wrap gap-3">
            <input
              required
              value={joinCode}
              onChange={(e) => setJoinCode(e.target.value)}
              placeholder="Enter join code (e.g. VV-8F3K2A)"
              className="min-w-[240px] flex-1 rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs text-[#172C2B]"
            />
            <button
              type="submit"
              disabled={joinMutation.isPending}
              className="rounded-xl bg-[#087F80] px-4 py-2 text-xs font-semibold text-[#073B3A] font-bold hover:opacity-90 disabled:opacity-50"
            >
              {joinMutation.isPending ? 'Joining...' : 'Join Classroom'}
            </button>
          </form>
        </GlassPanel>
      )}

      {classroomsQuery.isLoading && <LoadingBlock label="Loading classrooms..." />}
      {classroomsQuery.isError && <ErrorBanner error={classroomsQuery.error} />}

      {classroomsQuery.data && classroomsQuery.data.length > 0 && (
        <div className="grid gap-4 md:grid-cols-3">
          {classroomsQuery.data.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => {
                setSelectedClassroomId(c.id);
                setInspectingAssignmentId(null);
              }}
              className={`rounded-2xl border p-4 text-left transition ${
                activeId === c.id
                  ? 'border-[#12B8AE]/45 bg-[#DDF8F2]'
                  : 'border-[#C9E4DE] bg-[#FFFFFF] hover:border-[#C9E4DE]'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-bold text-[#172C2B]">{c.name}</h3>
                <span className="rounded-lg bg-[#DDF8F2] px-2 py-0.5 font-mono text-[11px] text-[#087F80]">
                  {c.join_code}
                </span>
              </div>
              <p className="mt-1 text-xs text-[#6F8582]">{c.institution || 'QuickBite Bengaluru'}</p>
              <div className="mt-2 flex items-center justify-between text-[11px] text-[#6F8582]">
                <span>
                  {c.member_count} enrolled · {c.assignment_count} assignments
                </span>
                {!isEducator && c.my_membership_status && (
                  <span
                    className={`rounded-md px-1.5 py-0.5 font-semibold uppercase ${
                      c.my_membership_status === 'approved'
                        ? 'bg-[#DDF8F2] text-[#087F80]'
                        : 'bg-[#DDF8F2] text-[#087F80]'
                    }`}
                  >
                    {c.my_membership_status}
                  </span>
                )}
              </div>
            </button>
          ))}
        </div>
      )}

      {/* Educator Workspace: Roster + Assignments + Submission Inspector */}
      {activeId && isEducator && (
        <div className="grid gap-6 lg:grid-cols-2">
          <GlassPanel className="p-6">
            <h2 className="flex items-center gap-2 text-base font-bold text-[#172C2B]">
              <UserPlus className="h-4 w-4 text-[#087F80]" />
              Student Roster &amp; Invitations
            </h2>
            <form onSubmit={handleInvite} className="mt-4 flex gap-2">
              <input
                type="email"
                required
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="Registered student email"
                className="flex-1 rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs text-[#172C2B]"
              />
              <button
                type="submit"
                disabled={inviteMutation.isPending}
                className="rounded-xl bg-[#087F80] px-3 py-2 text-xs font-semibold text-[#073B3A] font-bold"
              >
                Invite
              </button>
            </form>

            <div className="mt-4 space-y-2">
              {membershipsQuery.data?.map((m) => (
                <div
                  key={m.id}
                  className="flex items-center justify-between rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs"
                >
                  <div>
                    <div className="font-semibold text-[#172C2B]">{m.student_name}</div>
                    <div className="text-[#6F8582]">
                      {m.student_email} · <span className="uppercase">{m.status}</span>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    {m.status !== 'approved' && (
                      <button
                        type="button"
                        aria-label={`Approve ${m.student_name}`}
                        disabled={membershipStatusMutation.isPending}
                        onClick={() => {
                          setFeedback(null);
                          membershipStatusMutation.mutate({ membershipId: m.id, status: 'approved' });
                        }}
                        className="inline-flex items-center gap-1 rounded-lg bg-[#DDF8F2] px-2.5 py-1 font-semibold text-[#087F80] hover:bg-[#087F80]/30 disabled:opacity-50"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                      </button>
                    )}
                    {m.status !== 'revoked' && (
                      <button
                        type="button"
                        aria-label={`Revoke ${m.student_name}`}
                        disabled={membershipStatusMutation.isPending}
                        onClick={() => {
                          setFeedback(null);
                          membershipStatusMutation.mutate({ membershipId: m.id, status: 'revoked' });
                        }}
                        className="inline-flex items-center gap-1 rounded-lg bg-[#F43F5E]/20 px-2.5 py-1 font-semibold text-[#F43F5E] hover:bg-[#F43F5E]/30 disabled:opacity-50"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Revoke
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </GlassPanel>

          <GlassPanel className="p-6">
            <h2 className="flex items-center gap-2 text-base font-bold text-[#172C2B]">
              <ClipboardList className="h-4 w-4 text-[#087F80]" />
              Assignments &amp; Submissions
            </h2>
            <form onSubmit={handleCreateAssignment} className="mt-4 space-y-2">
              <input
                required
                minLength={3}
                value={assignmentTitle}
                onChange={(e) => setAssignmentTitle(e.target.value)}
                placeholder="Assignment title (e.g. Complete Marketing Arena Mission)"
                className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs text-[#172C2B]"
              />
              <textarea
                rows={2}
                value={assignmentInstructions}
                onChange={(e) => setAssignmentInstructions(e.target.value)}
                placeholder="Instructions (optional)"
                className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs text-[#172C2B]"
              />
              <button
                type="submit"
                disabled={assignmentMutation.isPending}
                className="rounded-xl bg-[#087F80] px-4 py-2 text-xs font-semibold text-[#073B3A] font-bold"
              >
                Publish Assignment
              </button>
            </form>

            <div className="mt-4 space-y-3">
              {assignmentsQuery.data?.map((a) => (
                <div key={a.id} className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-3 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <div className="font-semibold text-[#172C2B]">{a.title}</div>
                    <button
                      type="button"
                      onClick={() =>
                        setInspectingAssignmentId(inspectingAssignmentId === a.id ? null : a.id)
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-[#DDF8F2] px-2 py-1 text-[11px] font-semibold text-[#087F80] hover:bg-[#087F80]/30"
                    >
                      <FileCheck2 className="h-3.5 w-3.5" />
                      {inspectingAssignmentId === a.id
                        ? 'Hide Submissions'
                        : `View Submissions (${a.submissions_count})`}
                    </button>
                  </div>
                  {a.instructions && <p className="mt-1 text-[#6F8582]">{a.instructions}</p>}

                  {inspectingAssignmentId === a.id && (
                    <div className="mt-3 space-y-2 border-t border-[#C9E4DE] pt-3">
                      {submissionsQuery.isLoading && (
                        <p className="text-[#6F8582]">Loading submissions...</p>
                      )}
                      {submissionsQuery.data && submissionsQuery.data.length === 0 && (
                        <p className="text-[#6F8582]">No student submissions yet.</p>
                      )}
                      {submissionsQuery.data?.map((sub) => (
                        <div
                          key={sub.id}
                          className="rounded-lg border border-[#12B8AE]/45 bg-[#FFFFFF] p-2.5"
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-semibold text-[#172C2B]">
                              {sub.student_name} ({sub.student_email})
                            </span>
                            <span className="uppercase text-[#087F80]">{sub.status}</span>
                          </div>
                          <p className="mt-1 text-[#172C2B]">{sub.submission_notes}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </GlassPanel>
        </div>
      )}

      {/* Student Pending Approval Notice (Zero 403 Requests) */}
      {isPendingStudent && activeClassroom && (
        <InfoCallout title="Pending Educator Approval">
          Your membership in <strong>{activeClassroom.name}</strong> is currently{' '}
          <strong className="uppercase">{activeClassroom.my_membership_status}</strong>. Published
          assignments and submission controls will unlock automatically once your educator approves
          your enrollment.
        </InfoCallout>
      )}

      {/* Approved Student Assignments & Submission Workspace */}
      {isApprovedStudent && activeClassroom && (
        <GlassPanel className="p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-[#172C2B]">
                <ClipboardList className="h-4 w-4 text-[#087F80]" />
                Published Assignments — {activeClassroom.name}
              </h2>
              <p className="mt-1 text-xs text-[#6F8582]">
                Complete your QuickBite Bengaluru simulation work and submit your assignment reflection below.
              </p>
            </div>
            <Link
              to="/onboarding"
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#DDF8F2] px-3 py-2 text-xs font-semibold text-[#087F80] ring-1 ring-[#087F80]/35 hover:bg-[#087F80]/25"
            >
              <Rocket className="h-3.5 w-3.5" />
              Launch / Resume QuickBite
            </Link>
          </div>

          {assignmentsQuery.isLoading && <LoadingBlock label="Loading classroom assignments..." />}
          {assignmentsQuery.isError && <ErrorBanner error={assignmentsQuery.error} />}

          {assignmentsQuery.data && assignmentsQuery.data.length === 0 && (
            <p className="mt-4 text-xs text-[#6F8582]">
              No published assignments in this classroom yet.
            </p>
          )}

          <div className="mt-4 space-y-4">
            {assignmentsQuery.data?.map((a) => {
              const isSubmitted = Boolean(a.my_submission_status);
              const draftText = submissionDrafts[a.id] ?? '';
              return (
                <div
                  key={a.id}
                  className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-4 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-bold text-[#172C2B]">{a.title}</h3>
                    <div className="flex items-center gap-2">
                      {a.due_at && (
                        <span className="inline-flex items-center gap-1 text-[#6F8582]">
                          <Clock className="h-3.5 w-3.5" />
                          Due {new Date(a.due_at).toLocaleDateString()}
                        </span>
                      )}
                      <Badge variant={isSubmitted ? 'emerald' : 'amber'}>
                        {isSubmitted ? 'Submitted' : 'Open'}
                      </Badge>
                    </div>
                  </div>
                  {a.instructions && <p className="mt-1.5 text-[#172C2B]">{a.instructions}</p>}

                  {isSubmitted ? (
                    <p className="mt-3 inline-flex items-center gap-1.5 font-semibold text-[#087F80]">
                      <CheckCircle2 className="h-4 w-4" />
                      Submitted — visible to your educator for review.
                    </p>
                  ) : (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        setFeedback(null);
                        submitAssignmentMutation.mutate({ assignmentId: a.id, notes: draftText });
                      }}
                      className="mt-3 space-y-2"
                    >
                      <textarea
                        required
                        minLength={10}
                        rows={2}
                        aria-label={`Submission notes for ${a.title}`}
                        value={draftText}
                        onChange={(e) =>
                          setSubmissionDrafts((prev) => ({ ...prev, [a.id]: e.target.value }))
                        }
                        placeholder="Summarize your QuickBite strategy, decisions, and key outcomes (min 10 characters)..."
                        className="w-full rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] px-3 py-2 text-xs text-[#172C2B]"
                      />
                      <button
                        type="submit"
                        disabled={submitAssignmentMutation.isPending || draftText.trim().length < 10}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-[#087F80] px-3.5 py-2 text-xs font-semibold text-[#073B3A] font-bold hover:bg-[#7A68F5] disabled:opacity-50"
                      >
                        <Send className="h-3.5 w-3.5" />
                        {submitAssignmentMutation.isPending ? 'Submitting...' : 'Submit Assignment'}
                      </button>
                    </form>
                  )}
                </div>
              );
            })}
          </div>
        </GlassPanel>
      )}
    </div>
  );
}
