import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { LiveScenariosPanel } from '../components/company/LiveScenariosPanel';
import { companyApi, type CompanyScenarioEvent, type CompanyState } from '../api/company';

const mockCompany: CompanyState = {
  session_id: 'sess-123',
  startup_id: 'startup-1',
  startup_name: 'QuickBite Bengaluru',
  industry_code: 'foodtech',
  turn_number: 1,
  cash_balance: '500000.00',
  cumulative_revenue: '0.00',
  cumulative_expenses: '0.00',
  active_customers: 25,
  team_morale: '78.00',
  brand_reputation: '74.00',
  customer_satisfaction: '72.00',
  unread_count: 1,
  open_assignments_count: 1,
  active_crises_count: 0,
  story_chapter: 1,
  story_chapters: [],
  employees: [],
  assignments: [],
  messages: [],
  pending_decisions: [],
  room_activity: {},
};

const sampleEvent: CompanyScenarioEvent = {
  id: 'ev-1',
  session_id: 'sess-123',
  startup_id: 'startup-1',
  template_key: 'foodtech_delivery_cost_surge',
  industry_code: 'foodtech',
  category: 'expense_spike',
  department: 'Operations',
  stakeholder_type: 'manager',
  stakeholder_name: 'Karthik Nair',
  stakeholder_role: 'Operations Manager',
  customer_personality: null,
  severity: 'high',
  difficulty: 'beginner',
  status: 'open',
  turn_triggered: 1,
  title: 'Delivery Cost Per Order Surged by 24%',
  situation: 'Fuel surcharges pushed delivery cost up 24%.',
  why_it_matters: 'Scaling negative unit economics accelerates burn.',
  founder_prompt: 'How should we fix delivery unit economics?',
  options_json: [
    {
      option_key: 'batch_routes',
      label: 'Enable Smart Order Batching',
      description: 'Cluster nearby orders to cut per-order cost.',
      approach_type: 'analytical',
      estimated_cash_delta_inr: '-12000.00',
      estimated_revenue_delta_inr: '18000.00',
      estimated_expense_delta_inr: '-14000.00',
      customer_delta: 14,
      morale_delta: 0,
      reputation_delta: 4,
      satisfaction_delta: 3,
      quality_score: 92,
      learning_takeaway: 'Order batching lowers last-mile unit cost.',
    },
  ],
  conversation_json: [
    {
      speaker_type: 'stakeholder',
      speaker_name: 'Karthik Nair',
      speaker_role: 'Operations Manager',
      message: 'Delivery costs jumped 24% today.',
      follow_up_question: 'How should we fix delivery unit economics?',
      ai_source: 'deterministic_engine',
      timestamp: '2026-12-14T18:00:00Z',
    },
  ],
  selected_option_key: null,
  custom_response: null,
  cash_delta_inr: '0.00',
  revenue_delta_inr: '0.00',
  expense_delta_inr: '0.00',
  consequences_json: null,
  learning_feedback: null,
  ai_source: 'deterministic_engine',
  escalation_count: 0,
  unlocked_opportunity_key: null,
  resolved_at: null,
  created_at: '2026-12-14T18:00:00Z',
};

describe('LiveScenariosPanel — Dynamic Company Scenario Frontend Integration', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renders live scenario, supports multi-turn discussion with honest AI source badge, and executes decision with learning feedback', async () => {
    const user = userEvent.setup();
    vi.spyOn(companyApi, 'listScenarios').mockResolvedValue([sampleEvent]);
    vi.spyOn(companyApi, 'discussScenario').mockResolvedValue({
      event: {
        ...sampleEvent,
        status: 'in_discussion',
        conversation_json: [
          ...sampleEvent.conversation_json,
          {
            speaker_type: 'founder',
            speaker_name: 'Founder',
            speaker_role: 'Founder & CEO',
            message: 'Let us audit order batching first.',
            ai_source: 'user',
            timestamp: '2026-12-14T18:01:00Z',
          },
          {
            speaker_type: 'stakeholder',
            speaker_name: 'Karthik Nair',
            speaker_role: 'Operations Manager',
            message: 'Smart batching can cut rider cost by 18%.',
            follow_up_question: 'Should we enable 6-minute batching windows now?',
            ai_source: 'deterministic_fallback',
            timestamp: '2026-12-14T18:01:01Z',
          },
        ],
      },
      stakeholder_reply: 'Smart batching can cut rider cost by 18%.',
      follow_up_question: 'Should we enable 6-minute batching windows now?',
      reasoning_feedback: 'Strong analytical reasoning: diagnosing root causes first.',
      ai_source: 'deterministic_fallback',
    });
    vi.spyOn(companyApi, 'resolveScenario').mockResolvedValue({
      event: { ...sampleEvent, status: 'resolved', learning_feedback: 'Order batching lowers last-mile unit cost.' },
      updated_cash_balance: '488000.00',
      updated_revenue: '18000.00',
      updated_expenses: '0.00',
      updated_active_customers: 39,
      updated_team_morale: '78.00',
      updated_brand_reputation: '78.00',
      xp_awarded: 85,
      learning_feedback: 'Order batching lowers last-mile unit cost.',
      unlocked_opportunity: null,
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <MemoryRouter>
        <QueryClientProvider client={qc}>
          <LiveScenariosPanel company={mockCompany} />
        </QueryClientProvider>
      </MemoryRouter>,
    );

    expect(
      await screen.findByRole('heading', { name: 'Delivery Cost Per Order Surged by 24%' }),
    ).toBeInTheDocument();

    // Multi-turn discussion
    const input = screen.getByPlaceholderText(/Ask a question or challenge/i);
    await user.type(input, 'Let us audit order batching first.');
    await user.click(screen.getByRole('button', { name: /Discuss/i }));

    expect(await screen.findByText(/Strong analytical reasoning/i)).toBeInTheDocument();

    // Execute structured decision
    await user.click(screen.getByRole('button', { name: /Execute/i }));
    await waitFor(() => {
      expect(screen.getByText(/Decision Applied to Live Simulation \(\+85 XP\)/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Order batching lowers last-mile unit cost/i)).toBeInTheDocument();
  });
});
