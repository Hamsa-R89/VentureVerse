import { Link, useParams } from 'react-router-dom';
import { ArrowRight, BrainCircuit, MessageSquare, Network, Sparkles, Trophy } from 'lucide-react';
import { Badge, GlassPanel, GlowButton, InfoCallout } from '../components/ui/Primitives';

interface PersonaCard {
  id: string;
  name: string;
  title: string;
  backedBy: string;
  description: string;
  exampleQuestions: string[];
  routeSuffix: string;
  ctaLabel: string;
  accent: string;
}

const AI_PERSONAS: PersonaCard[] = [
  {
    id: 'professor_nova',
    name: 'Professor Nova',
    title: 'Concept Connections Guide',
    backedBy: 'Backed by Concept Connector AI (Google Gemini)',
    description: 'Helps you understand how Marketing, Finance, Operations, HR, and Technology concepts influence each other.',
    exampleQuestions: [
      'How does Customer Acquisition affect Delivery Capacity?',
      'Why does Customer Satisfaction drive long-term Retention?',
    ],
    routeSuffix: 'connect-the-dots',
    ctaLabel: 'Open Concept Connector',
    accent: 'text-[#087F80]',
  },
  {
    id: 'strategy_sage',
    name: 'Strategy Sage',
    title: 'Socratic Business Mentor',
    backedBy: 'Backed by Socratic Business Mentor & Strategy Advisor (Google Gemini)',
    description: 'Reads your live persisted cash balance, decisions, and crises to guide you with probing strategic questions.',
    exampleQuestions: [
      'Should I expand capacity before increasing marketing spend next turn?',
      'What trade-offs am I taking with my current pricing strategy?',
    ],
    routeSuffix: 'mentor',
    ctaLabel: 'Talk to Strategy Sage',
    accent: 'text-[#087F80]',
  },
  {
    id: 'finance_mentor',
    name: 'Finance Mentor',
    title: 'Unit Economics & Runway Advisor',
    backedBy: 'Backed by Finance Specialist Advisor (Google Gemini)',
    description: 'Analyzes your persisted revenue, burn rate, fixed/variable costs, and unit margins without fabricating figures.',
    exampleQuestions: [
      'How many turns of cash runway do I have at my current burn rate?',
      'Which expense category is compressing my net profit?',
    ],
    routeSuffix: 'advisors',
    ctaLabel: 'Consult Finance Mentor',
    accent: 'text-[#087F80]',
  },
  {
    id: 'operations_expert',
    name: 'Operations Expert',
    title: 'Capacity & Fulfilment Advisor',
    backedBy: 'Backed by Operations & HR Specialist Advisors (Google Gemini)',
    description: 'Diagnoses fulfilment bottlenecks, unfulfilled demand, fleet/service utilization, and team workload.',
    exampleQuestions: [
      'Why did my fulfilment rate drop after my last marketing campaign?',
      'How much capacity investment do I need to stay above 95% fulfilment?',
    ],
    routeSuffix: 'advisors',
    ctaLabel: 'Consult Operations Expert',
    accent: 'text-[#087F80]',
  },
  {
    id: 'marketing_expert',
    name: 'Marketing Expert',
    title: 'Acquisition & ROI Advisor',
    backedBy: 'Backed by Marketing Specialist Advisor (Google Gemini)',
    description: 'Guides customer segmentation, channel allocation, CAC efficiency, and sustainable growth.',
    exampleQuestions: [
      'Which channel gave me the lowest CAC for my target audience?',
      'How do I improve Marketing ROI without overflowing capacity?',
    ],
    routeSuffix: 'advisors',
    ctaLabel: 'Consult Marketing Expert',
    accent: 'text-[#087F80]',
  },
  {
    id: 'dr_rubric',
    name: 'Dr. Rubric',
    title: '5-Criterion Learning Evaluator',
    backedBy: 'Backed by Learning Evaluator AI (Google Gemini)',
    description: 'Assesses your written reflections across Concept Accuracy, Connections, Trade-Offs, Application, and Explanation.',
    exampleQuestions: [
      'Evaluate my Turn 1 reflection against the 5-criterion mastery rubric.',
      'What concrete improvements will raise my Decision Reasoning score?',
    ],
    routeSuffix: 'reflections',
    ctaLabel: 'Submit Reflection for Evaluation',
    accent: 'text-[#087F80]',
  },
];

export function AIPersonaSelectionPage() {
  const { sessionId } = useParams<{ sessionId: string }>();

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="border-b border-[#C9E4DE] pb-5">
        <Badge variant="indigo">
          <BrainCircuit className="h-3.5 w-3.5" />
          <span>AI Mentor &amp; Advisory Hall</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#172C2B] sm:text-3xl">Choose Your AI Guide</h1>
        <p className="mt-1 max-w-3xl text-sm text-[#6F8582]">
          Every guide below is a presentation persona wired directly to a real Google Gemini capability reading your
          persisted PostgreSQL business state.
        </p>
      </div>

      <InfoCallout title="Honest AI Grounding">
        AI mentors explain concepts, highlight trade-offs, and cite your actual persisted metrics—they never fabricate
        numbers or bypass backend simulation rules.
      </InfoCallout>

      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {AI_PERSONAS.map((p) => (
          <GlassPanel key={p.id} className="vv-quest-card flex flex-col justify-between rounded-2xl p-5">
            <div className="space-y-3">
              <div className="flex items-center justify-between gap-2">
                <span className={`text-xs font-bold uppercase tracking-wider ${p.accent}`}>{p.title}</span>
                <Sparkles className="h-4 w-4 text-[#087F80]" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-[#172C2B]">{p.name}</h2>
                <p className="mt-0.5 text-[11px] font-medium text-[#087F80]">{p.backedBy}</p>
              </div>
              <p className="text-xs text-[#172C2B]">{p.description}</p>
              <div className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-3 text-[11px] text-[#6F8582]">
                <p className="font-semibold text-[#172C2B]">Example prompts:</p>
                <ul className="mt-1 space-y-1">
                  {p.exampleQuestions.map((q) => (
                    <li key={q}>&ldquo;{q}&rdquo;</li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="mt-4 border-t border-[#C9E4DE] pt-3">
              <Link to={sessionId ? `/sessions/${sessionId}/${p.routeSuffix}` : '/startups'} className="block">
                <GlowButton variant="secondary" className="w-full justify-center">
                  {p.routeSuffix === 'connect-the-dots' ? (
                    <Network className="h-4 w-4" />
                  ) : p.routeSuffix === 'reflections' ? (
                    <Trophy className="h-4 w-4" />
                  ) : (
                    <MessageSquare className="h-4 w-4" />
                  )}
                  <span>{p.ctaLabel}</span>
                  <ArrowRight className="h-4 w-4" />
                </GlowButton>
              </Link>
            </div>
          </GlassPanel>
        ))}
      </div>
    </div>
  );
}
