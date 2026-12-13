import { Link, useNavigate } from 'react-router-dom';
import { useMutation } from '@tanstack/react-query';
import { ArrowRight, BookOpen, CheckCircle2, Compass, Globe2, Rocket, Sparkles } from 'lucide-react';
import { tutorialApi } from '../api/startups';
import { MiniatureDepartmentScene } from '../components/three/environments/MiniatureDepartmentScene';
import { Badge, ErrorBanner, GlassPanel, GlowButton } from '../components/ui/Primitives';

export function ChooseJourneyPage() {
  const navigate = useNavigate();

  const startTutorialMutation = useMutation({
    mutationFn: tutorialApi.startQuickBite,
    onSuccess: () => navigate('/tutorial'),
  });

  return (
    <div className="mx-auto max-w-5xl space-y-8 py-2">
      <div className="text-center">
        <Badge variant="indigo">
          <Compass className="h-3.5 w-3.5" />
          <span>Step 1 of Your Adventure · Choose Your Path</span>
        </Badge>
        <h1 className="mt-3 text-3xl font-extrabold text-[#F5F7FF] sm:text-4xl">
          Choose Your Startup Journey
        </h1>
        <p className="mx-auto mt-2 max-w-2xl text-sm text-[#9BA9C2]">
          Start with our guided beginner training world or jump straight into building your own startup in any
          industry. You can switch between both worlds at any time.
        </p>
      </div>

      {startTutorialMutation.error ? <ErrorBanner error={startTutorialMutation.error} /> : null}

      <div className="grid gap-6 md:grid-cols-2">
        {/* Option 1: QuickBite Guided Tutorial */}
        <GlassPanel elevated className="vv-quest-card flex flex-col justify-between rounded-3xl p-7">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <Badge variant="teal">
                <BookOpen className="h-3.5 w-3.5" />
                <span>Recommended for Beginners</span>
              </Badge>
              <span className="vv-gold-badge rounded-full px-2.5 py-0.5 text-[11px] font-bold">
                9 Guided Lessons
              </span>
            </div>

            <div>
              <h2 className="text-2xl font-bold text-[#F5F7FF]">QuickBite Guided Tutorial</h2>
              <p className="mt-2 text-sm text-[#C5D1E8]">
                Learn how to build and operate a business by playing a guided startup simulation.
              </p>
            </div>

            <MiniatureDepartmentScene
              department="operations"
              industryCode="foodtech"
              title="QuickBite Bengaluru · Miniature Ops Hub"
              metrics={['Seed Capital: ₹5,00,000', '9 Guided Lessons', '5 Departments']}
              accentColor="#37d6c0"
              height={175}
            />

            <div className="rounded-2xl border border-white/10 bg-[#080D1C]/65 p-4 text-xs text-[#9BA9C2] space-y-2">
              <p className="font-semibold text-[#37D6C0]">What you will master in QuickBite Bengaluru:</p>
              {[
                'How a ₹5,00,000 seed-funded startup earns revenue and manages cash flow',
                'How Marketing, Finance, Operations, HR, and Technology depend on each other',
                'Executing real simulation turns, campaigns, crises, and verified missions',
              ].map((item) => (
                <div key={item} className="flex gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#39D9A5]" />
                  <span>{item}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="mt-6">
            <GlowButton
              type="button"
              className="w-full justify-center"
              disabled={startTutorialMutation.isPending}
              onClick={() => startTutorialMutation.mutate()}
            >
              <BookOpen className="h-4 w-4" />
              <span>
                {startTutorialMutation.isPending ? 'Launching QuickBite World...' : 'Play Guided Tutorial'}
              </span>
              <ArrowRight className="h-4 w-4" />
            </GlowButton>
          </div>
        </GlassPanel>

        {/* Option 2: Create My Own Startup */}
        <GlassPanel elevated className="vv-quest-card flex flex-col justify-between rounded-3xl p-7">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <Badge variant="indigo">
                <Sparkles className="h-3.5 w-3.5" />
                <span>Any Industry · AI Studio</span>
              </Badge>
              <span className="rounded-full bg-[#8B7CFF]/20 px-2.5 py-0.5 text-[11px] font-bold text-[#C4B5FD]">
                7+ Business Models
              </span>
            </div>

            <div>
              <h2 className="text-2xl font-bold text-[#F5F7FF]">Create My Own Startup</h2>
              <p className="mt-2 text-sm text-[#C5D1E8]">
                Bring your own startup idea and build your own business.
              </p>
            </div>

            <MiniatureDepartmentScene
              department="studio"
              industryCode="saas"
              title="Founder's Startup Studio · Any Industry"
              metrics={['7+ Business Models', 'AI Business Canvas', 'Custom Capital']}
              accentColor="#10b981"
              height={175}
            />

            <div className="rounded-2xl border border-white/10 bg-[#080D1C]/65 p-4 text-xs text-[#9BA9C2] space-y-2">
              <p className="font-semibold text-[#A78BFA]">Build across any industry:</p>
              {[
                'SaaS, FinTech, HealthTech, EdTech, AgriTech, E-commerce, TravelTech, or Custom',
                'Generate an editable AI Business Model Canvas with clear assumptions',
                'Approve your custom capital & model to launch an independent playable venture',
              ].map((item) => (
                <div key={item} className="flex gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#8B7CFF]" />
                  <span>{item}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="mt-6">
            <Link to="/startup-studio" className="block">
              <GlowButton variant="secondary" className="w-full justify-center">
                <Rocket className="h-4 w-4" />
                <span>Create My Own Startup</span>
                <ArrowRight className="h-4 w-4" />
              </GlowButton>
            </Link>
          </div>
        </GlassPanel>
      </div>

      <div className="flex justify-center">
        <Link
          to="/universe"
          className="inline-flex items-center gap-2 text-xs font-medium text-[#37D6C0] hover:underline"
        >
          <Globe2 className="h-4 w-4" />
          <span>Or explore the 3D Startup Universe Map first</span>
        </Link>
      </div>
    </div>
  );
}
