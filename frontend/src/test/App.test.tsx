import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from '../context/AuthContext';
import { AppRoutes } from '../App';
import { ApiError } from '../api/client';
import { ErrorBanner } from '../components/ui/Primitives';
import { formatINR, formatPercent } from '../lib/format';

function renderAt(initialEntries: string[]) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter initialEntries={initialEntries}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe('VentureVerse Frontend — Isolated Unit & Integration Tests', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('redirects unauthenticated users from protected routes to /login', async () => {
    renderAt(['/onboarding']);
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /sign in to ventureverse/i })).toBeInTheDocument();
    });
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
    // Onboarding queries after redirect
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } }),
    );
    vi.stubGlobal('fetch', fetchMock);

    const user = userEvent.setup();
    renderAt(['/register']);

    await user.type(screen.getByLabelText(/full name/i), 'Riya Verma');
    await user.type(screen.getByLabelText(/email address/i), 'founder@quickbite.edu');
    await user.type(screen.getByLabelText(/password/i), 'QuickBite!2026');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringContaining('/auth/register'),
        expect.objectContaining({ method: 'POST' }),
      );
    });
    expect(localStorage.getItem('vv_access_token')).toBe('tok-access-12345678901234567890');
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
    localStorage.setItem('vv_access_token', 'tok-valid-12345678901234567890');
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
      expect(screen.getByText('Decision Arena')).toBeInTheDocument();
      expect(screen.getByText('Theory to Reality')).toBeInTheDocument();
      expect(screen.getByText('QuickBite Bengaluru')).toBeInTheDocument();
    });
  });
});
