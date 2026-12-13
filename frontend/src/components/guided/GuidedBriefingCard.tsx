import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Compass, HelpCircle, Sparkles, X } from 'lucide-react';
import { Badge, GlowButton } from '../ui/Primitives';

interface GuidedBriefingCardProps {
  stepBadge: string;
  title: string;
  whatIsHappening: string;
  whyItMatters: string;
  decisionRequired: string;
  expectedConsequences: string;
  glossary?: Array<{ term: string; meaning: string }>;
  nextActionLabel?: string;
  nextActionTo?: string;
  defaultOpen?: boolean;
}

export function GuidedBriefingCard({
  stepBadge,
  title,
  whatIsHappening,
  whyItMatters,
  decisionRequired,
  expectedConsequences,
  glossary,
  nextActionLabel,
  nextActionTo,
  defaultOpen = true,
}: GuidedBriefingCardProps) {
  const [open, setOpen] = useState(defaultOpen);
  const [showGlossary, setShowGlossary] = useState(false);

  if (!open) {
    return (
      <div className="flex items-center justify-between rounded-2xl border border-[#8B7CFF]/30 bg-[#111834]/80 px-4 py-2.5 text-xs">
        <div className="flex items-center gap-2 text-[#C5D1E8]">
          <Compass className="h-4 w-4 text-[#37D6C0]" />
          <span>
            <strong className="text-[#F5F7FF]">{stepBadge}:</strong> {title}
          </span>
        </div>
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="inline-flex items-center gap-1 rounded-lg border border-white/15 px-2.5 py-1 text-xs font-medium text-[#37D6C0] hover:bg-white/10"
        >
          <HelpCircle className="h-3.5 w-3.5" />
          <span>Show Guided Briefing</span>
        </button>
      </div>
    );
  }

  return (
    <section
      aria-label={`Guided briefing: ${title}`}
      className="vv-glass-elevated rounded-2xl p-5"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-1">
          <Badge variant="teal">
            <Sparkles className="h-3.5 w-3.5" />
            <span>{stepBadge}</span>
          </Badge>
          <h2 className="text-base font-bold text-[#F5F7FF] sm:text-lg">{title}</h2>
        </div>
        <button
          type="button"
          aria-label="Dismiss guided briefing"
          onClick={() => setOpen(false)}
          className="rounded-lg p-1.5 text-[#9BA9C2] hover:bg-white/10 hover:text-[#F5F7FF]"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-white/10 bg-[#080D1C]/65 p-3 text-xs">
          <p className="font-semibold text-[#37D6C0]">1. What is happening?</p>
          <p className="mt-1 text-[#D6E0F5]">{whatIsHappening}</p>
        </div>
        <div className="rounded-xl border border-white/10 bg-[#080D1C]/65 p-3 text-xs">
          <p className="font-semibold text-[#8B7CFF]">2. Why is it important?</p>
          <p className="mt-1 text-[#D6E0F5]">{whyItMatters}</p>
        </div>
        <div className="rounded-xl border border-white/10 bg-[#080D1C]/65 p-3 text-xs">
          <p className="font-semibold text-[#F6C453]">3. Your decision</p>
          <p className="mt-1 text-[#D6E0F5]">{decisionRequired}</p>
        </div>
        <div className="rounded-xl border border-white/10 bg-[#080D1C]/65 p-3 text-xs">
          <p className="font-semibold text-[#39D9A5]">4. Possible result</p>
          <p className="mt-1 text-[#D6E0F5]">{expectedConsequences}</p>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        {glossary && glossary.length > 0 ? (
          <button
            type="button"
            onClick={() => setShowGlossary((v) => !v)}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-[#A78BFA] hover:underline"
          >
            <HelpCircle className="h-3.5 w-3.5" />
            <span>{showGlossary ? 'Hide business terms' : 'Explain business terms'}</span>
          </button>
        ) : (
          <span />
        )}

        {nextActionLabel && nextActionTo ? (
          <Link to={nextActionTo}>
            <GlowButton variant="secondary">
              <span>{nextActionLabel}</span>
              <ArrowRight className="h-4 w-4" />
            </GlowButton>
          </Link>
        ) : null}
      </div>

      {showGlossary && glossary && glossary.length > 0 ? (
        <div className="mt-3 grid gap-2 border-t border-white/10 pt-3 sm:grid-cols-2">
          {glossary.map((g) => (
            <div key={g.term} className="rounded-lg bg-[#080D1C]/75 px-3 py-2 text-xs">
              <strong className="text-[#F5F7FF]">{g.term}:</strong>{' '}
              <span className="text-[#9BA9C2]">{g.meaning}</span>
            </div>
          ))}
        </div>
      ) : null}
    </section>
  );
}
