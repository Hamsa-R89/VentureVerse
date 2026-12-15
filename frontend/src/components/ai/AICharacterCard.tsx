import { Award, BrainCircuit, MessageSquare, Sparkles } from 'lucide-react';
import { Badge, GlassPanel, StatusIndicator } from '../ui/Primitives';

export type AIAgentRole = 'concept_connector' | 'business_mentor' | 'learning_evaluator';
export type AIAgentStatus = 'idle' | 'thinking' | 'ready' | 'error';

const AGENT_META: Record<
  AIAgentRole,
  {
    name: string;
    subtitle: string;
    description: string;
    accent: string;
    ring: string;
    icon: React.ComponentType<{ className?: string }>;
  }
> = {
  concept_connector: {
    name: 'Concept Connector AI',
    subtitle: 'Knowledge Graph & Causal Systems Guide',
    description:
      'Evaluates how QuickBite departments and business concepts drive each other using your persisted PostgreSQL concept graph.',
    accent: 'text-[#087F80]',
    ring: 'from-[#12B8AE]/30 to-[#087F80]/20 border-[#12B8AE]/45',
    icon: BrainCircuit,
  },
  business_mentor: {
    name: 'Socratic Business Mentor',
    subtitle: 'Strategic Trade-Off Coach',
    description:
      'Guides decisions with Socratic questions and contextual hints grounded strictly in your persisted business state — never fabricating numbers.',
    accent: 'text-[#087F80]',
    ring: 'from-[#087F80]/35 to-[#12B8AE]/20 border-[#12B8AE]/45',
    icon: MessageSquare,
  },
  learning_evaluator: {
    name: 'Learning Evaluator AI',
    subtitle: '5-Criterion Rubric & Mastery Assessor',
    description:
      'Scores your explanations and reflections across all 5 VentureVerse rubric criteria and maps evidence-gated mastery across 3 progress dimensions.',
    accent: 'text-[#087F80]',
    ring: 'from-[#087F80]/30 to-[#087F80]/20 border-[#12B8AE]/45',
    icon: Award,
  },
};

export function AICharacterCard({
  agent,
  status = 'idle',
  message,
  compact = false,
}: {
  agent: AIAgentRole;
  status?: AIAgentStatus;
  message?: string;
  compact?: boolean;
}) {
  const meta = AGENT_META[agent];
  const Icon = meta.icon;

  const statusMap: Record<AIAgentStatus, { dot: 'online' | 'active' | 'warning' | 'critical'; text: string }> = {
    idle: { dot: 'online', text: 'Ready · Gemini API' },
    thinking: { dot: 'active', text: 'Analyzing persisted context...' },
    ready: { dot: 'online', text: 'Grounded response ready' },
    error: { dot: 'critical', text: 'Provider error / unavailable' },
  };

  return (
    <GlassPanel elevated className={compact ? 'p-4' : 'p-5'}>
      <div className="flex items-start gap-3.5">
        <div
          className={`relative flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border bg-gradient-to-br ${meta.ring} ${
            status === 'thinking' ? 'animate-pulse' : ''
          }`}
        >
          <Icon className={`h-6 w-6 ${meta.accent}`} />
          <Sparkles className="absolute -right-1 -top-1 h-3.5 w-3.5 text-[#087F80]" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-bold text-[#172C2B]">{meta.name}</h3>
            <StatusIndicator status={statusMap[status].dot} label={statusMap[status].text} />
          </div>
          <p className="mt-0.5 text-xs font-medium text-[#087F80]">{meta.subtitle}</p>
          <p className="mt-1.5 text-xs leading-relaxed text-[#6F8582]">
            {message || meta.description}
          </p>
          {!compact ? (
            <div className="mt-3 flex flex-wrap gap-1.5">
              <Badge variant="indigo">Read-Only Simulation Grounding</Badge>
              <Badge variant="teal">Structured Gemini Output</Badge>
            </div>
          ) : null}
        </div>
      </div>
    </GlassPanel>
  );
}
