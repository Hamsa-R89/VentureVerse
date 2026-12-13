import { apiRequest } from './client';

export interface ClassroomResponse {
  id: string;
  educator_id: string;
  scenario_id: string;
  scenario_slug: string | null;
  name: string;
  description: string | null;
  institution: string | null;
  join_code: string;
  is_active: boolean;
  member_count: number;
  assignment_count: number;
  my_membership_status: 'invited' | 'pending' | 'approved' | 'revoked' | null;
  created_at: string;
  updated_at: string;
}

export interface ClassroomMembershipResponse {
  id: string;
  classroom_id: string;
  student_id: string;
  student_name: string;
  student_email: string;
  status: 'invited' | 'pending' | 'approved' | 'revoked';
  joined_at: string | null;
  revoked_at: string | null;
  created_at: string;
}

export interface ClassroomAssignmentResponse {
  id: string;
  classroom_id: string;
  scenario_id: string;
  mission_id: string | null;
  mission_code: string | null;
  title: string;
  instructions: string | null;
  due_at: string | null;
  is_published: boolean;
  submissions_count: number;
  my_submission_status: 'submitted' | 'reviewed' | null;
  created_at: string;
}

export interface AssignmentSubmissionResponse {
  id: string;
  assignment_id: string;
  classroom_id: string;
  student_id: string;
  student_name: string;
  student_email: string;
  game_session_id: string | null;
  submission_notes: string;
  status: 'submitted' | 'reviewed';
  submitted_at: string;
  created_at: string;
}

export interface StudentProgressRow {
  student_id: string;
  student_name: string;
  student_email: string;
  sessions_count: number;
  completed_sessions: number;
  missions_completed: number;
  decisions_count: number;
  assignments_submitted: number;
  latest_cash_balance: string | null;
  average_rubric_score: string | null;
  last_activity_at: string | null;
}

export interface ClassroomAnalyticsResponse {
  classroom_id: string;
  classroom_name: string;
  days_window: number;
  approved_students: number;
  pending_students: number;
  total_sessions: number;
  completed_sessions: number;
  total_decisions: number;
  total_missions_completed: number;
  total_submissions: number;
  average_rubric_score: string | null;
  average_cash_balance: string | null;
  assignments_count: number;
  students: StudentProgressRow[];
}

export const classroomApi = {
  list: () => apiRequest<ClassroomResponse[]>('/classrooms'),
  create: (body: { name: string; description?: string; institution?: string; scenario_slug?: string }) =>
    apiRequest<ClassroomResponse>('/classrooms', { method: 'POST', body }),
  joinByCode: (join_code: string) =>
    apiRequest<ClassroomMembershipResponse>('/classrooms/join', {
      method: 'POST',
      body: { join_code },
    }),
  inviteStudent: (classroomId: string, student_email: string) =>
    apiRequest<ClassroomMembershipResponse>(`/classrooms/${classroomId}/invitations`, {
      method: 'POST',
      body: { student_email },
    }),
  listMemberships: (classroomId: string) =>
    apiRequest<ClassroomMembershipResponse[]>(`/classrooms/${classroomId}/memberships`),
  updateMembership: (classroomId: string, membershipId: string, status: 'approved' | 'revoked') =>
    apiRequest<ClassroomMembershipResponse>(`/classrooms/${classroomId}/memberships/${membershipId}`, {
      method: 'PATCH',
      body: { status },
    }),
  listAssignments: (classroomId: string) =>
    apiRequest<ClassroomAssignmentResponse[]>(`/classrooms/${classroomId}/assignments`),
  createAssignment: (
    classroomId: string,
    body: { title: string; instructions?: string; mission_code?: string; due_at?: string | null },
  ) =>
    apiRequest<ClassroomAssignmentResponse>(`/classrooms/${classroomId}/assignments`, {
      method: 'POST',
      body,
    }),
  submitAssignment: (
    classroomId: string,
    assignmentId: string,
    body: { submission_notes: string; game_session_id?: string | null },
  ) =>
    apiRequest<AssignmentSubmissionResponse>(
      `/classrooms/${classroomId}/assignments/${assignmentId}/submissions`,
      { method: 'POST', body },
    ),
  listSubmissions: (classroomId: string, assignmentId: string) =>
    apiRequest<AssignmentSubmissionResponse[]>(
      `/classrooms/${classroomId}/assignments/${assignmentId}/submissions`,
    ),
  getAnalytics: (classroomId: string, days = 30) =>
    apiRequest<ClassroomAnalyticsResponse>(`/classrooms/${classroomId}/analytics?days=${days}`),
};
