import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BookOpen,
  Compass,
  Cpu,
  Globe2,
  Rocket,
  ShieldCheck,
  Sparkles,
  Trophy,
} from 'lucide-react';
import { IsometricScene, type SceneBuilding } from '../components/3d/IsometricScene';
import { AICharacterCard } from '../components/ai/AICharacterCard';
import { Badge, GlassPanel, GlowButton } from '../components/ui/Primitives';

export function LandingPage() {
  const [previewBuilding, setPreviewBuilding] = useState<SceneBuilding | null>(null);

  return (
    <div className="vv-ambient-bg min-h-screen text-[#F5F7FF]">
      {/* Adventure Top Bar */}
      <header className="sticky top-0 z-30 border-b border-[#8B7CFF]/20 bg-[#080D1C]/85 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 lg:px-8">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#8B7CFF] via-[#A78BFA] to-[#37D6C0] text-xs font-extrabold text-[#080D1C] shadow-[0_0_20px_rgba(139,124,255,0.55)]">
              VV
            </span>
            <div>
              <span className="text-lg font-extrabold tracking-tight text-[#F5F7FF]">VentureVerse</span>
              <span className="ml-2 hidden rounded-full bg-[#8B7CFF]/20 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#C4B5FD] sm:inline">
                3D Startup Adventure
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link
              to="/login"
              className="rounded-xl px-4 py-2 text-xs font-semibold text-[#C5D1E8] transition hover:bg-white/5 hover:text-[#F5F7FF]"
            >
              Sign in
            </Link>
            <Link to="/register">
              <GlowButton variant="primary" className="px-4 py-2 text-xs">
                <span>Start Your Journey</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </GlowButton>
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-20 px-4 py-10 lg:px-8 lg:py-14">
        {/* Immersive 3D Floating Islands Hero */}
        <section className="grid items-center gap-10 lg:grid-cols-12">
          <div className="space-y-6 lg:col-span-5">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="indigo">
                <Sparkles className="h-3.5 w-3.5" />
                <span>3D Entrepreneurship Adventure Game</span>
              </Badge>
              <span className="vv-gold-badge rounded-full px-2.5 py-0.5 text-[11px] font-bold">
                Any Industry · Live AI Guides
              </span>
            </div>

            <h1 className="text-4xl font-extrabold leading-[1.08] tracking-tight text-[#F5F7FF] sm:text-5xl">
              Don&apos;t Just Learn Business.{' '}
              <span className="bg-gradient-to-r from-[#A78BFA] via-[#8B7CFF] to-[#37D6C0] bg-clip-text text-transparent">
                Experience It.
              </span>
            </h1>

            <p className="text-base leading-relaxed text-[#C5D1E8]">
              Explore a living 3D miniature startup campus, master real business operations in our guided{' '}
              <strong className="text-[#37D6C0]">QuickBite Bengaluru</strong> tutorial, or launch your own
              venture across SaaS, FinTech, EdTech, E-commerce, AgriTech, and more—backed by a deterministic
              financial engine and live Google Gemini mentors.
            </p>

            {/* Primary Adventure CTA */}
            <div className="flex flex-wrap gap-3">
              <Link to="/register">
                <GlowButton variant="primary">
                  <Rocket className="h-4 w-4" />
                  <span>Start Your Journey</span>
                  <ArrowRight className="h-4 w-4" />
                </GlowButton>
              </Link>
              <a href="#two-worlds">
                <GlowButton variant="secondary">
                  <Compass className="h-4 w-4" />
                  <span>Explore the Worlds</span>
                </GlowButton>
              </a>
            </div>

            {/* Adventure HUD Highlights */}
            <div className="grid grid-cols-3 gap-2.5 pt-2">
              {[
                { label: 'Training World', value: 'QuickBite 9-Step' },
                { label: 'Custom Studio', value: '7+ Industries' },
                { label: 'Simulation', value: '100% Real Math' },
              ].map((s) => (
                <div key={s.label} className="vv-hud-pill rounded-2xl px-3 py-2.5 text-center">
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-[#9BA9C2]">{s.label}</p>
                  <p className="mt-0.5 text-xs font-bold text-[#F5F7FF]">{s.value}</p>
                </div>
              ))}
            </div>
          </div>

          {/* 3D Floating Islands Stage */}
          <div id="interactive-city" className="space-y-3 lg:col-span-7">
            <div className="vv-glass-elevated overflow-hidden rounded-3xl p-3">
              <IsometricScene
                height={440}
                title="VentureVerse — Interactive 3D Miniature Startup Campus"
                onSelectBuilding={(b) => setPreviewBuilding(b)}
              />
            </div>
            {previewBuilding ? (
              <GlassPanel className="flex flex-wrap items-center justify-between gap-3 rounded-2xl px-4 py-3 text-xs">
                <div>
                  <span className="font-bold text-[#37D6C0]">{previewBuilding.name}</span>
                  <span className="mx-2 text-slate-600">·</span>
                  <span className="text-[#C5D1E8]">{previewBuilding.subtitle}</span>
                </div>
                <Link to="/register" className="font-semibold text-[#A78BFA] hover:underline">
                  Enter world →
                </Link>
              </GlassPanel>
            ) : null}
          </div>
        </section>

        {/* Two Distinct Adventure Paths */}
        <section id="two-worlds" className="space-y-6">
          <div className="text-center">
            <Badge variant="teal">
              <Globe2 className="h-3.5 w-3.5" />
              <span>Two Connected Adventures</span>
            </Badge>
            <h2 className="mt-2 text-2xl font-extrabold sm:text-3xl">
              Learn on QuickBite. Build Your Own Empire.
            </h2>
            <p className="mx-auto mt-2 max-w-2xl text-sm text-[#9BA9C2]">
              Every beginner starts with crystal-clear guidance—one screen, one task, one verified outcome at a time.
            </p>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <GlassPanel elevated className="vv-quest-card rounded-3xl p-7">
              <Badge variant="teal">
                <BookOpen className="h-3.5 w-3.5" />
                <span>Path A · Beginner Tutorial World</span>
              </Badge>
              <h3 className="mt-3 text-xl font-bold text-[#F5F7FF]">QuickBite Bengaluru Guided Tutorial</h3>
              <p className="mt-2 text-sm text-[#C5D1E8]">
                Start with ₹5,00,000 seed capital and learn step-by-step how Finance, Marketing, Operations, HR, and
                Technology work together through 9 interactive lessons and real verified missions.
              </p>
              <div className="mt-5">
                <Link to="/register">
                  <GlowButton variant="secondary">
                    <span>Play QuickBite Tutorial</span>
                    <ArrowRight className="h-4 w-4" />
                  </GlowButton>
                </Link>
              </div>
            </GlassPanel>

            <GlassPanel elevated className="vv-quest-card rounded-3xl p-7">
              <Badge variant="indigo">
                <Sparkles className="h-3.5 w-3.5" />
                <span>Path B · Startup Idea Studio</span>
              </Badge>
              <h3 className="mt-3 text-xl font-bold text-[#F5F7FF]">Create &amp; Operate Your Own Startup</h3>
              <p className="mt-2 text-sm text-[#C5D1E8]">
                Bring your own idea in SaaS, FinTech, EdTech, E-commerce, AgriTech, or any custom industry. Generate
                an editable AI Business Model Canvas, customize assumptions, and run real simulation turns.
              </p>
              <div className="mt-5">
                <Link to="/register">
                  <GlowButton variant="primary">
                    <span>Build Your Own Startup</span>
                    <ArrowRight className="h-4 w-4" />
                  </GlowButton>
                </Link>
              </div>
            </GlassPanel>
          </div>
        </section>

        {/* Adventure Quest Loop */}
        <section className="space-y-6">
          <div className="max-w-2xl">
            <Badge variant="indigo">How the Adventure Works</Badge>
            <h2 className="mt-2 text-2xl font-bold sm:text-3xl">
              Guided Step-by-Step Gameplay — Never Feel Lost
            </h2>
          </div>
          <div className="grid gap-4 md:grid-cols-4">
            {[
              {
                icon: Compass,
                step: 'Quest 01',
                title: 'Choose Your World',
                desc: 'Pick QuickBite Tutorial or design your own startup in Startup Idea Studio.',
              },
              {
                icon: Rocket,
                step: 'Quest 02',
                title: 'Execute Real Decisions',
                desc: 'Allocate capital, set pricing, and launch campaigns on a deterministic engine.',
              },
              {
                icon: ShieldCheck,
                step: 'Quest 03',
                title: 'Conquer Boardroom Crises',
                desc: 'Analyze 5 executive perspectives and protect runway when real metrics trigger alerts.',
              },
              {
                icon: Trophy,
                step: 'Quest 04',
                title: 'Verify & Level Up',
                desc: 'Complete PostgreSQL-verified missions, earn badges, and inspect analytics.',
              },
            ].map(({ icon: Icon, step, title, desc }) => (
              <GlassPanel key={title} className="vv-quest-card rounded-2xl p-5">
                <div className="flex items-center justify-between">
                  <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#8B7CFF]/20 text-[#A78BFA]">
                    <Icon className="h-4 w-4" />
                  </div>
                  <span className="text-[11px] font-bold uppercase tracking-wider text-[#37D6C0]">{step}</span>
                </div>
                <h3 className="mt-3 text-sm font-bold text-[#F5F7FF]">{title}</h3>
                <p className="mt-1.5 text-xs text-[#9BA9C2]">{desc}</p>
              </GlassPanel>
            ))}
          </div>
        </section>

        {/* Three Specialized AI Mentors (Preserved Exact Titles) */}
        <section className="space-y-6">
          <div className="max-w-2xl">
            <Badge variant="indigo">
              <Cpu className="h-3.5 w-3.5" />
              <span>Grounded Google Gemini AI Guides + 6 Specialist Advisors</span>
            </Badge>
            <h2 className="mt-2 text-2xl font-bold sm:text-3xl">
              AI Mentors That Cite Your Real Metrics — Never Fabricated Numbers
            </h2>
          </div>
          <div className="grid gap-4 lg:grid-cols-3">
            <AICharacterCard agent="concept_connector" status="ready" />
            <AICharacterCard agent="business_mentor" status="ready" />
            <AICharacterCard agent="learning_evaluator" status="ready" />
          </div>
        </section>

        {/* Adventure CTA Footer */}
        <GlassPanel
          elevated
          className="flex flex-col items-center justify-between gap-6 rounded-3xl p-8 text-center sm:flex-row sm:text-left"
        >
          <div>
            <span className="vv-gold-badge rounded-full px-3 py-0.5 text-[11px] font-bold">
              Free Local &amp; Classroom Edition
            </span>
            <h2 className="mt-2 text-2xl font-extrabold text-[#F5F7FF]">
              Ready to launch your first startup world?
            </h2>
            <p className="mt-1 text-sm text-[#9BA9C2]">
              Create a Student or Educator account in seconds and step straight into the 3D Startup Universe.
            </p>
          </div>
          <Link to="/register">
            <GlowButton variant="primary">
              <Rocket className="h-4 w-4" />
              <span>Start Your Journey</span>
              <ArrowRight className="h-4 w-4" />
            </GlowButton>
          </Link>
        </GlassPanel>
      </main>
    </div>
  );
}
