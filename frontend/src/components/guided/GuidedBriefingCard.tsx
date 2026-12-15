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
      <div className="flex items-center justify-between rounded-2xl border border-[#12B8AE]/45 bg-[#111834]/80 px-4 py-2.5 text-xs">
        <div className="flex items-center gap-2 text-[#172C2B]">
          <Compass className="h-4 w-4 text-[#087F80]" />
          <span>
            <strong className="text-[#172C2B]">{stepBadge}:</strong> {title}
          </span>
        </div>
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="inline-flex items-center gap-1 rounded-lg border border-[#C9E4DE] px-2.5 py-1 text-xs font-medium text-[#087F80] hover:bg-[#DDF8F2]"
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
          <h2 className="text-base font-bold text-[#172C2B] sm:text-lg">{title}</h2>
        </div>
        <button
          type="button"
          aria-label="Dismiss guided briefing"
          onClick={() => setOpen(false)}
          className="rounded-lg p-1.5 text-[#6F8582] hover:bg-[#DDF8F2] hover:text-[#172C2B]"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-3 text-xs">
          <p className="font-semibold text-[#087F80]">1. What is happening?</p>
          <p className="mt-1 text-[#172C2B]">{whatIsHappening}</p>
        </div>
        <div className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-3 text-xs">
          <p className="font-semibold text-[#087F80]">2. Why is it important?</p>
          <p className="mt-1 text-[#172C2B]">{whyItMatters}</p>
        </div>
        <div className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-3 text-xs">
          <p className="font-semibold text-[#087F80]">3. Your decision</p>
          <p className="mt-1 text-[#172C2B]">{decisionRequired}</p>
        </div>
        <div className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-3 text-xs">
          <p className="font-semibold text-[#087F80]">4. Possible result</p>
          <p className="mt-1 text-[#172C2B]">{expectedConsequences}</p>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        {glossary && glossary.length > 0 ? (
          <button
            type="button"
            onClick={() => setShowGlossary((v) => !v)}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-[#087F80] hover:underline"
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
        <div className="mt-3 grid gap-2 border-t border-[#C9E4DE] pt-3 sm:grid-cols-2">
          {glossary.map((g) => (
            <div key={g.term} className="rounded-lg bg-[#FFFFFF] px-3 py-2 text-xs">
              <strong className="text-[#172C2B]">{g.term}:</strong>{' '}
              <span className="text-[#6F8582]">{g.meaning}</span>
            </div>
          ))}
        </div>
      ) : null}
    </section>
  );
}
