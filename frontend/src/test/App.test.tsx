import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from '../context/AuthContext';
import { AccessibilityProvider } from '../context/AccessibilityContext';
import { AppRoutes } from '../App';
import { ApiError, clearAuthTokens, getAccessToken, setAuthTokens } from '../api/client';
import { ErrorBanner } from '../components/ui/Primitives';
import { IsometricScene } from '../components/3d/IsometricScene';
import { AICharacterCard } from '../components/ai/AICharacterCard';
import { formatINR, formatPercent } from '../lib/format';

function renderAt(initialEntries: string[]) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <AccessibilityProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={initialEntries}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </AccessibilityProvider>
    </QueryClientProvider>,
  );
}

describe('VentureVerse 3D Frontend — Unit & Integration Tests', () => {
  beforeEach(() => {
    localStorage.clear();
    clearAuthTokens();
    vi.restoreAllMocks();
  });

  it('renders Screen 01 Landing Page with hero headline, 3D scene fallback, and 3 AI mentors', async () => {
    renderAt(['/']);
    await waitFor(() => {
      expect(screen.getByText(/Don't Just Learn Business/i)).toBeInTheDocument();
      expect(screen.getByText(/Concept Connector AI/i)).toBeInTheDocument();
      expect(screen.getByText(/Socratic Business Mentor/i)).toBeInTheDocument();
      expect(screen.getByText(/Learning Evaluator AI/i)).toBeInTheDocument();
    });
  });

  it('redirects unauthenticated users from protected routes to /login', async () => {
    renderAt(['/onboarding']);
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /sign in to ventureverse/i })).toBeInTheDocument();
    });
  });

  it('renders IsometricScene accessible fallback when WebGL is unavailable and fires onSelectBuilding', async () => {
    const onSelect = vi.fn();
    const user = userEvent.setup();
    render(<IsometricScene onSelectBuilding={onSelect} />);

    // In jsdom WebGL is unavailable, so accessible department grid renders automatically
    const marketingBtn = screen.getByRole('button', { name: /Marketing Arena/i });
    await user.click(marketingBtn);
    expect(onSelect).toHaveBeenCalledWith(expect.objectContaining({ id: 'marketing' }));
  });

  it('renders AICharacterCard states (thinking, ready, error) honestly', () => {
    const { rerender } = render(<AICharacterCard agent="business_mentor" status="thinking" />);
    expect(screen.getByText(/Analyzing persisted context/i)).toBeInTheDocument();

    rerender(<AICharacterCard agent="learning_evaluator" status="error" />);
    expect(screen.getByText(/Provider error \/ unavailable/i)).toBeInTheDocument();
  });

  it('renders registration form and submits credentials to real /api/v1/auth/register', async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          user: {
            id: 'u1',
            email: 'founder@quickbite.edu',
            full_name: 'Riya Verma',
            role: 'learner',
            is_active: true,
            is_verified: false,
            last_login_at: null,
            created_at: '2026-12-12T10:00:00Z',
            updated_at: '2026-12-12T10:00:00Z',
          },
          profile: {
            id: 'p1',
            user_id: 'u1',
            institution: null,
            academic_level: null,
            experience_level: 'beginner',
            learning_goals: null,
            preferred_language: 'en',
            total_sessions_completed: 0,
            highest_score: null,
            metadata_json: {},
            created_at: '2026-12-12T10:00:00Z',
            updated_at: '2026-12-12T10:00:00Z',
          },
          tokens: {
            access_token: 'tok-access-12345678901234567890',
            refresh_token: 'tok-refresh-12345678901234567890',
            token_type: 'bearer',
            expires_in: 3600,
          },
        }),
        { status: 201, headers: { 'Content-Type': 'application/json' } },
      ),
    );
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } }),
    );
    vi.stubGlobal('fetch', fetchMock);

    const user = userEvent.setup();
    renderAt(['/register']);

    await waitFor(() => {
      expect(screen.getByLabelText(/full name/i)).toBeInTheDocument();
    });
    await user.type(screen.getByLabelText(/full name/i), 'Riya Verma');
    await user.type(screen.getByLabelText(/email address/i), 'founder@quickbite.edu');
    await user.type(screen.getByLabelText(/^password$/i), 'QuickBite!2026');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringContaining('/auth/register'),
        expect.objectContaining({ method: 'POST', credentials: 'include' }),
      );
    });
    // Phase 11: Access token is stored in memory only, never in localStorage
    expect(getAccessToken()).toBe('tok-access-12345678901234567890');
    expect(localStorage.getItem('vv_access_token')).toBeNull();
    expect(localStorage.getItem('vv_refresh_token')).toBeNull();
  });

  it('honestly renders AI unavailable (503) and rate-limited (429) states without fabricating output', () => {
    const unavailable = new ApiError('Gemini AI provider is not configured.', 503, 'ai_provider_unavailable');
    const { rerender } = render(<ErrorBanner error={unavailable} />);
    expect(screen.getByText(/temporarily unavailable/i)).toBeInTheDocument();
    expect(screen.getByText(/Gemini AI provider is not configured/i)).toBeInTheDocument();

    const rateLimited = new ApiError('Too many AI requests.', 429, 'rate_limited', 45);
    rerender(<ErrorBanner error={rateLimited} />);
    expect(screen.getByText(/rate limit reached/i)).toBeInTheDocument();
    expect(screen.getByText(/45 seconds/i)).toBeInTheDocument();
  });

  it('formats Indian Rupee currency and nullable percentages accurately', () => {
    expect(formatINR('500000.00')).toContain('5,00,000');
    expect(formatPercent(null)).toBe('N/A');
    expect(formatPercent('85.5')).toBe('85.5%');
  });

  it('renders onboarding journeys, scenarios, and session list for authenticated learners', async () => {
    setAuthTokens({ access_token: 'tok-valid-12345678901234567890' });
    const fetchMock = vi.fn().mockImplementation((input: string) => {
      const url = String(input);
      if (url.endsWith('/learners/me')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              account: {
                id: 'u1',
                email: 'learner@quickbite.edu',
                full_name: 'Kiran Rao',
                role: 'learner',
                is_active: true,
                is_verified: false,
                last_login_at: null,
                created_at: '2026-12-12T10:00:00Z',
                updated_at: '2026-12-12T10:00:00Z',
              },
              profile: {
                id: 'p1',
                user_id: 'u1',
                institution: 'IIM Bengaluru',
                academic_level: 'MBA',
                experience_level: 'intermediate',
                learning_goals: 'Unit economics',
                preferred_language: 'en',
                total_sessions_completed: 0,
                highest_score: null,
                metadata_json: { selected_journey: 'decision_arena', onboarding_completed: true },
                created_at: '2026-12-12T10:00:00Z',
                updated_at: '2026-12-12T10:00:00Z',
              },
            }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      if (url.endsWith('/scenarios/journeys')) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                slug: 'connect_the_dots',
                title: 'Connect the Dots',
                tagline: 'Map concepts',
                description: 'Concept graph journey',
                recommended_for: 'All learners',
                primary_workspace_route: 'connect-the-dots',
                mission_codes: ['M1_CONCEPT_MAP'],
              },
              {
                slug: 'decision_arena',
                title: 'Decision Arena',
                tagline: 'Lead QuickBite',
                description: 'Simulation journey',
                recommended_for: 'All learners',
                primary_workspace_route: 'decision-arena',
                mission_codes: ['M2_MARKETING_ARENA'],
              },
              {
                slug: 'theory_to_reality',
                title: 'Theory to Reality',
                tagline: 'Apply frameworks',
                description: 'SWOT & Break-Even',
                recommended_for: 'All learners',
                primary_workspace_route: 'frameworks',
                mission_codes: ['M4_REFLECTION_EVAL'],
              },
            ]),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      if (url.endsWith('/scenarios')) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: 'sc1',
                slug: 'quickbite-bengaluru',
                title: 'QuickBite Bengaluru',
                subtitle: 'Hyperlocal food delivery startup',
                industry: 'Food Delivery',
                city: 'Bengaluru',
                currency_code: 'INR',
                initial_capital: '500000.00',
                total_turns: 6,
                difficulty_level: 'beginner',
                is_active: true,
              },
            ]),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } }),
      );
    });
    vi.stubGlobal('fetch', fetchMock);

    renderAt(['/onboarding']);

    await waitFor(() => {
      expect(screen.getByText(/Welcome, Kiran Rao/i)).toBeInTheDocument();
      expect(screen.getByText('Connect the Dots')).toBeInTheDocument();
      expect(screen.getAllByText('Decision Arena').length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText('Theory to Reality')).toBeInTheDocument();
      expect(screen.getByText('QuickBite Bengaluru')).toBeInTheDocument();
    });
  });

  it('P1: supports Student/Educator role selection on /register, blocks admin option, and submits role="educator"', async () => {
    const fetchMock = vi.fn().mockImplementation((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith('/auth/register')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              user: {
                id: 'u-edu',
                email: 'prof@university.edu',
                full_name: 'Prof. Meera',
                role: 'educator',
                is_active: true,
                is_verified: false,
                last_login_at: null,
                created_at: '2026-12-13T10:00:00Z',
                updated_at: '2026-12-13T10:00:00Z',
              },
              profile: {
                id: 'p-edu',
                user_id: 'u-edu',
                institution: null,
                academic_level: null,
                experience_level: 'beginner',
                learning_goals: null,
                preferred_language: 'en',
                total_sessions_completed: 0,
                highest_score: null,
                metadata_json: {},
                created_at: '2026-12-13T10:00:00Z',
                updated_at: '2026-12-13T10:00:00Z',
              },
              tokens: {
                access_token: 'edu-access-jwt',
                refresh_token: 'edu-refresh-tok',
                token_type: 'bearer',
                expires_in: 900,
              },
            }),
            { status: 201, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } }),
      );
    });
    vi.stubGlobal('fetch', fetchMock);

    renderAt(['/register']);
    const user = userEvent.setup();

    const studentRadio = await screen.findByRole('radio', { name: /Student/i });
    const educatorRadio = screen.getByRole('radio', { name: /Educator/i });
    expect(studentRadio).toBeChecked();
    expect(screen.queryByRole('radio', { name: /Admin/i })).not.toBeInTheDocument();

    await user.click(educatorRadio);
    expect(educatorRadio).toBeChecked();

    await user.type(screen.getByLabelText(/Full name/i), 'Prof. Meera');
    await user.type(screen.getByLabelText(/Email address/i), 'prof@university.edu');
    await user.type(screen.getByLabelText(/^Password$/i), 'StrongPass123!');
    await user.click(screen.getByRole('button', { name: /Create account/i }));

    await waitFor(() => {
      const registerCall = fetchMock.mock.calls.find(([u]) => String(u).endsWith('/auth/register'));
      expect(registerCall).toBeDefined();
      const body = JSON.parse(String(registerCall?.[1]?.body ?? '{}'));
      expect(body.role).toBe('educator');
    });
  });

  it('P2: Decision Arena badge, heading, and submit button display consistent current turn number (no off-by-one)', async () => {
    setAuthTokens({ access_token: 'valid-access' });
    const fetchMock = vi.fn().mockImplementation((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith('/learners/me')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              account: {
                id: 'u1',
                email: 'learner@example.com',
                full_name: 'Kiran Rao',
                role: 'learner',
                is_active: true,
                is_verified: false,
                last_login_at: null,
                created_at: '2026-12-13T10:00:00Z',
                updated_at: '2026-12-13T10:00:00Z',
              },
              profile: {
                id: 'p1',
                user_id: 'u1',
                institution: null,
                academic_level: null,
                experience_level: 'beginner',
                learning_goals: null,
                preferred_language: 'en',
                total_sessions_completed: 0,
                highest_score: null,
                metadata_json: {},
                created_at: '2026-12-13T10:00:00Z',
                updated_at: '2026-12-13T10:00:00Z',
              },
            }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      if (url.endsWith('/sessions/sess-1/state')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: 'st1',
              session_id: 'sess-1',
              turn_number: 2,
              cash_balance: '388512.40',
              cumulative_revenue: '39508.40',
              cumulative_expenses: '150996.00',
              monthly_burn_rate: '111487.60',
              active_customers: 233,
              total_orders: 430,
              average_order_value: '304.00',
              customer_acquisition_cost: '190.50',
              customer_retention_rate: '72.10',
              brand_reputation: '55.38',
              market_share: '1.20',
              operational_capacity: 430,
              team_morale: '74.00',
              extra_metrics: { customer_satisfaction: '67.50' },
              updated_at: '2026-12-13T10:00:00Z',
            }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } }),
      );
    });
    vi.stubGlobal('fetch', fetchMock);

    renderAt(['/sessions/sess-1/decision-arena']);

    await waitFor(
      () => {
        expect(screen.getByText(/Decision Arena & Live AI Mentor · Turn 2/i)).toBeInTheDocument();
        expect(screen.getByRole('heading', { name: /Execute Turn 2 Decision/i })).toBeInTheDocument();
        expect(screen.getByRole('button', { name: /Submit Decision & Run Turn 2/i })).toBeInTheDocument();
      },
      { timeout: 8000 },
    );
    expect(screen.queryByText(/Execute Turn 3 Decision/i)).not.toBeInTheDocument();
  });

  it('P2: hides Educator Dashboard nav link for learners and shows it for educators', async () => {
    const makeFetchForRole = (role: 'learner' | 'educator') =>
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith('/learners/me')) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                account: {
                  id: `u-${role}`,
                  email: `${role}@example.com`,
                  full_name: role === 'educator' ? 'Dr. Rao' : 'Student Rao',
                  role,
                  is_active: true,
                  is_verified: false,
                  last_login_at: null,
                  created_at: '2026-12-13T10:00:00Z',
                  updated_at: '2026-12-13T10:00:00Z',
                },
                profile: {
                  id: `p-${role}`,
                  user_id: `u-${role}`,
                  institution: null,
                  academic_level: null,
                  experience_level: 'beginner',
                  learning_goals: null,
                  preferred_language: 'en',
                  total_sessions_completed: 0,
                  highest_score: null,
                  metadata_json: {},
                  created_at: '2026-12-13T10:00:00Z',
                  updated_at: '2026-12-13T10:00:00Z',
                },
              }),
              { status: 200, headers: { 'Content-Type': 'application/json' } },
            ),
          );
        }
        return Promise.resolve(
          new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } }),
        );
      });

    // 1. Learner account: Educator Dashboard link hidden, Classrooms link visible
    setAuthTokens({ access_token: 'learner-jwt' });
    vi.stubGlobal('fetch', makeFetchForRole('learner'));
    const learnerView = renderAt(['/profile']);
    await waitFor(() => {
      expect(screen.getByRole('link', { name: /Classrooms/i })).toBeInTheDocument();
    });
    expect(screen.queryByRole('link', { name: /Educator Dashboard/i })).not.toBeInTheDocument();
    learnerView.unmount();

    // 2. Educator account: Educator Dashboard link visible
    setAuthTokens({ access_token: 'educator-jwt' });
    vi.stubGlobal('fetch', makeFetchForRole('educator'));
    renderAt(['/profile']);
    await waitFor(() => {
      expect(screen.getByRole('link', { name: /Educator Dashboard/i })).toBeInTheDocument();
    });
  });

  it('P2: guards GET /assignments for pending students (zero 403 calls) and renders pending notice', async () => {
    setAuthTokens({ access_token: 'pending-stu-jwt' });
    const fetchMock = vi.fn().mockImplementation((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith('/learners/me')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              account: {
                id: 'u-pend',
                email: 'pending@example.com',
                full_name: 'Pending Learner',
                role: 'learner',
                is_active: true,
                is_verified: false,
                last_login_at: null,
                created_at: '2026-12-13T10:00:00Z',
                updated_at: '2026-12-13T10:00:00Z',
              },
              profile: {
                id: 'p-pend',
                user_id: 'u-pend',
                institution: null,
                academic_level: null,
                experience_level: 'beginner',
                learning_goals: null,
                preferred_language: 'en',
                total_sessions_completed: 0,
                highest_score: null,
                metadata_json: {},
                created_at: '2026-12-13T10:00:00Z',
                updated_at: '2026-12-13T10:00:00Z',
              },
            }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      if (url.endsWith('/classrooms')) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: 'c-pend',
                educator_id: 'ed1',
                scenario_id: 'sc1',
                scenario_slug: 'quickbite-bengaluru',
                name: 'Pending Cohort',
                description: null,
                institution: 'BBS',
                join_code: 'VV-PEND01',
                is_active: true,
                member_count: 0,
                assignment_count: 1,
                my_membership_status: 'pending',
                created_at: '2026-12-13T10:00:00Z',
                updated_at: '2026-12-13T10:00:00Z',
              },
            ]),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } }),
      );
    });
    vi.stubGlobal('fetch', fetchMock);

    renderAt(['/classrooms']);

    await waitFor(
      () => {
        expect(screen.getByText(/Pending Educator Approval/i)).toBeInTheDocument();
      },
      { timeout: 6000 },
    );

    const assignmentCalls = fetchMock.mock.calls.filter(([u]) => String(u).includes('/assignments'));
    expect(assignmentCalls).toHaveLength(0);
  });

  it('P2: renders published assignments for approved student and submits notes via POST /submissions', async () => {
    setAuthTokens({ access_token: 'approved-stu-jwt' });
    const fetchMock = vi.fn().mockImplementation((input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith('/learners/me')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              account: {
                id: 'u-app',
                email: 'approved@example.com',
                full_name: 'Approved Learner',
                role: 'learner',
                is_active: true,
                is_verified: false,
                last_login_at: null,
                created_at: '2026-12-13T10:00:00Z',
                updated_at: '2026-12-13T10:00:00Z',
              },
              profile: {
                id: 'p-app',
                user_id: 'u-app',
                institution: null,
                academic_level: null,
                experience_level: 'beginner',
                learning_goals: null,
                preferred_language: 'en',
                total_sessions_completed: 0,
                highest_score: null,
                metadata_json: {},
                created_at: '2026-12-13T10:00:00Z',
                updated_at: '2026-12-13T10:00:00Z',
              },
            }),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      if (url.endsWith('/classrooms')) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: 'c-app',
                educator_id: 'ed1',
                scenario_id: 'sc1',
                scenario_slug: 'quickbite-bengaluru',
                name: 'Approved Cohort',
                description: null,
                institution: 'BBS',
                join_code: 'VV-APPR01',
                is_active: true,
                member_count: 1,
                assignment_count: 1,
                my_membership_status: 'approved',
                created_at: '2026-12-13T10:00:00Z',
                updated_at: '2026-12-13T10:00:00Z',
              },
            ]),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      if (url.endsWith('/classrooms/c-app/assignments')) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: 'a-1',
                classroom_id: 'c-app',
                scenario_id: 'sc1',
                mission_id: null,
                mission_code: null,
                title: 'QuickBite Unit Economics',
                instructions: 'Summarize your campaign ROI and cash runway.',
                due_at: null,
                is_published: true,
                submissions_count: 0,
                my_submission_status: null,
                created_at: '2026-12-13T10:00:00Z',
              },
            ]),
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      if (url.endsWith('/classrooms/c-app/assignments/a-1/submissions') && init?.method === 'POST') {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: 'sub-1',
              assignment_id: 'a-1',
              classroom_id: 'c-app',
              student_id: 'u-app',
              student_name: 'Approved Learner',
              student_email: 'approved@example.com',
              game_session_id: null,
              submission_notes: 'Scaled delivery capacity before marketing to protect ROI.',
              status: 'submitted',
              submitted_at: '2026-12-13T11:00:00Z',
              created_at: '2026-12-13T11:00:00Z',
            }),
            { status: 201, headers: { 'Content-Type': 'application/json' } },
          ),
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } }),
      );
    });
    vi.stubGlobal('fetch', fetchMock);

    renderAt(['/classrooms']);
    const user = userEvent.setup();

    const notesBox = await screen.findByLabelText(/Submission notes for QuickBite Unit Economics/i, {}, { timeout: 6000 });
    await user.type(notesBox, 'Scaled delivery capacity before marketing to protect ROI.');
    await user.click(screen.getByRole('button', { name: /Submit Assignment/i }));

    await waitFor(() => {
      const subCall = fetchMock.mock.calls.find(
        ([u, init]) => String(u).endsWith('/assignments/a-1/submissions') && init?.method === 'POST',
      );
      expect(subCall).toBeDefined();
    });
  });
});
