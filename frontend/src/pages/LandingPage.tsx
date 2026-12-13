import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Compass, Cpu, Layers, ShieldCheck, Sliders, Sparkles } from 'lucide-react';
import { IsometricScene, type SceneBuilding } from '../components/3d/IsometricScene';
import { AICharacterCard } from '../components/ai/AICharacterCard';
import { Badge, GlassPanel, GlowButton } from '../components/ui/Primitives';

export function LandingPage() {
  const [previewBuilding, setPreviewBuilding] = useState<SceneBuilding | null>(null);

  return (
    <div className="vv-ambient-bg min-h-screen text-[#F5F7FF]">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-white/10 bg-[#0B1020]/80 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 lg:px-8">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#8B7CFF] to-[#37D6C0] text-xs font-extrabold text-[#0B1020]">
              VV
            </span>
            <span className="text-lg font-bold tracking-tight">VentureVerse</span>
          </div>
          <div className="flex items-center gap-3">
            <Link
              to="/login"
              className="rounded-xl px-4 py-2 text-xs font-semibold text-[#9BA9C2] hover:text-[#F5F7FF]"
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

      <main className="mx-auto max-w-7xl space-y-20 px-4 py-12 lg:px-8 lg:py-16">
        {/* Hero Section */}
        <section className="grid items-center gap-10 lg:grid-cols-12">
          <div className="space-y-6 lg:col-span-5">
            <Badge variant="indigo">
              <Sparkles className="h-3.5 w-3.5" />
              <span>AI-Powered 3D Startup Simulation</span>
            </Badge>
            <h1 className="text-4xl font-extrabold leading-tight tracking-tight text-[#F5F7FF] sm:text-5xl">
              Don&apos;t Just Learn Business.{' '}
              <span className="bg-gradient-to-r from-[#8B7CFF] to-[#37D6C0] bg-clip-text text-transparent">
                Experience It.
              </span>
            </h1>
            <p className="text-base leading-relaxed text-[#9BA9C2]">
              Build your startup, make strategic decisions, manage crises and learn entrepreneurship
              through an AI-powered business simulation. Lead QuickBite Bengaluru with ₹5,00,000 in
              starting capital across deterministic financial models and live Gemini coaching.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link to="/register">
                <GlowButton variant="primary">
                  <span>Start Your Journey</span>
                  <ArrowRight className="h-4 w-4" />
                </GlowButton>
              </Link>
              <a href="#interactive-city">
                <GlowButton variant="secondary">
                  <Compass className="h-4 w-4" />
                  <span>Explore the Simulation</span>
                </GlowButton>
              </a>
            </div>
          </div>

          <div id="interactive-city" className="lg:col-span-7 space-y-3">
            <IsometricScene
              height={430}
              title="QuickBite Bengaluru — Interactive 3D Startup City"
              onSelectBuilding={(b) => setPreviewBuilding(b)}
            />
            {previewBuilding ? (
              <GlassPanel className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-xs">
                <div>
                  <span className="font-bold text-[#F5F7FF]">{previewBuilding.name}</span>
                  <span className="mx-2 text-slate-600">·</span>
                  <span className="text-[#9BA9C2]">{previewBuilding.subtitle}</span>
                </div>
                <Link to="/register" className="font-semibold text-[#37D6C0] hover:underline">
                  Enter workspace →
                </Link>
              </GlassPanel>
            ) : null}
          </div>
        </section>

        {/* How VentureVerse Works */}
        <section className="space-y-6">
          <div className="max-w-2xl">
            <Badge variant="teal">How It Works</Badge>
            <h2 className="mt-2 text-2xl font-bold sm:text-3xl">
              Deterministic Business Physics + Socratic AI Coaching
            </h2>
            <p className="mt-2 text-sm text-[#9BA9C2]">
              Every financial calculation runs in a transparent, reproducible Decimal engine on the
              backend while three specialized Gemini AI agents coach your reasoning.
            </p>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            {[
              {
                icon: Sliders,
                title: '1. Allocate Capital & Execute',
                desc: 'Manage QuickBite’s ₹5,00,000 capital across operations, pricing, team, tech, and a ₹1,00,000 Marketing Arena campaign.',
              },
              {
                icon: ShieldCheck,
                title: '2. Navigate Boardroom Crises',
                desc: 'Face deterministic crises triggered by real capacity bottlenecks or cash burn, with five structured executive perspectives.',
              },
              {
                icon: Layers,
                title: '3. Apply Frameworks & Master',
                desc: 'Complete SWOT, Customer Segmentation, and Break-Even analyses, submit reflections, and earn evidence-gated mastery.',
              },
            ].map(({ icon: Icon, title, desc }) => (
              <GlassPanel key={title} className="p-6">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#8B7CFF]/15 text-[#8B7CFF]">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-bold text-[#F5F7FF]">{title}</h3>
                <p className="mt-2 text-sm text-[#9BA9C2]">{desc}</p>
              </GlassPanel>
            ))}
          </div>
        </section>

        {/* Three Specialized AI Mentors */}
        <section className="space-y-6">
          <div className="max-w-2xl">
            <Badge variant="indigo">
              <Cpu className="h-3.5 w-3.5" />
              <span>Three Specialized Gemini AI Agents</span>
            </Badge>
            <h2 className="mt-2 text-2xl font-bold sm:text-3xl">
              Grounded AI Intelligence — Never Fabricated Numbers
            </h2>
          </div>
          <div className="grid gap-4 lg:grid-cols-3">
            <AICharacterCard agent="concept_connector" status="ready" />
            <AICharacterCard agent="business_mentor" status="ready" />
            <AICharacterCard agent="learning_evaluator" status="ready" />
          </div>
        </section>

        {/* CTA Footer */}
        <GlassPanel elevated className="flex flex-col items-center justify-between gap-6 p-8 text-center sm:flex-row sm:text-left">
          <div>
            <h2 className="text-xl font-bold text-[#F5F7FF]">
              Ready to take the CEO seat at QuickBite Bengaluru?
            </h2>
            <p className="mt-1 text-sm text-[#9BA9C2]">
              Create a learner account to start your persisted PostgreSQL simulation session.
            </p>
          </div>
          <div className="flex gap-3">
            <Link to="/register">
              <GlowButton variant="primary">
                <span>Create Learner Account</span>
                <ArrowRight className="h-4 w-4" />
              </GlowButton>
            </Link>
          </div>
        </GlassPanel>
      </main>

      <footer className="border-t border-white/10 py-6 text-center text-xs text-[#9BA9C2]">
        VentureVerse · AI-Powered Experiential Entrepreneurship Simulation · Built with FastAPI, PostgreSQL 18, Gemini AI &amp; Three.js
      </footer>
    </div>
  );
}
