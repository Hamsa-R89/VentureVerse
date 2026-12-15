import { Link, useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Archive, ArrowRight, BookOpen, Briefcase, PlusCircle, RotateCcw, Sparkles } from 'lucide-react';
import { startupApi } from '../api/startups';
import {
  Badge,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  LoadingBlock,
} from '../components/ui/Primitives';
import { formatINR } from '../lib/format';

export function StartupPortfolioPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const startupsQuery = useQuery({
    queryKey: ['startups'],
    queryFn: startupApi.list,
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: 'active' | 'archived' }) =>
      startupApi.updateStatus(id, status),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['startups'] }),
  });

  const approveMutation = useMutation({
    mutationFn: (id: string) => startupApi.approveAndLaunch(id),
    onSuccess: async (res) => {
      await queryClient.invalidateQueries({ queryKey: ['startups'] });
      navigate(`/sessions/${res.session_id}/hub`);
    },
  });

  if (startupsQuery.isLoading) {
    return <LoadingBlock label="Loading your startup portfolio..." />;
  }

  if (startupsQuery.error) {
    return <ErrorBanner error={startupsQuery.error} onRetry={() => void startupsQuery.refetch()} />;
  }

  const startups = startupsQuery.data ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 border-b border-[#C9E4DE] pb-5 sm:flex-row sm:items-end">
        <div>
          <Badge variant="indigo">
            <Briefcase className="h-3.5 w-3.5" />
            <span>Multi-Startup Portfolio</span>
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">Your Ventures &amp; Training Ground</h1>
          <p className="mt-1 text-sm text-[#6F8582]">
            Switch cleanly between the QuickBite Bengaluru beginner tutorial and your own independent startups.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/tutorial">
            <GlowButton variant="secondary">
              <BookOpen className="h-4 w-4" />
              <span>Play Guided Tutorial</span>
            </GlowButton>
          </Link>
          <Link to="/startup-studio">
            <GlowButton>
              <PlusCircle className="h-4 w-4" />
              <span>Create My Own Startup</span>
            </GlowButton>
          </Link>
        </div>
      </div>

      {/* Two Primary Entry Paths */}
      <div className="grid gap-4 md:grid-cols-2">
        <GlassPanel elevated className="flex flex-col justify-between p-6">
          <div>
            <Badge variant="teal">Path A · Training Ground</Badge>
            <h2 className="mt-2 text-lg font-bold text-[#172C2B]">Beginner Tutorial — QuickBite Bengaluru</h2>
            <p className="mt-1 text-xs text-[#6F8582]">
              Learn how departments, decisions, turns, marketing campaigns, crises, missions, and AI advisors work using
              the fictional ₹5,00,000 Bengaluru food-delivery startup.
            </p>
          </div>
          <div className="mt-4">
            <Link to="/tutorial">
              <GlowButton variant="secondary">
                <span>Open 9-Lesson Tutorial</span>
                <ArrowRight className="h-4 w-4" />
              </GlowButton>
            </Link>
          </div>
        </GlassPanel>

        <GlassPanel elevated className="flex flex-col justify-between p-6">
          <div>
            <Badge variant="indigo">Path B · Creation Ground</Badge>
            <h2 className="mt-2 text-lg font-bold text-[#172C2B]">Startup Idea Studio — Any Industry</h2>
            <p className="mt-1 text-xs text-[#6F8582]">
              Bring your own startup idea (SaaS, FinTech, EdTech, E-commerce, AgriTech, or custom). Generate an editable
              Business Model Canvas and run it on the generic simulation engine.
            </p>
          </div>
          <div className="mt-4">
            <Link to="/startup-studio">
              <GlowButton>
                <Sparkles className="h-4 w-4" />
                <span>Launch Idea Studio</span>
                <ArrowRight className="h-4 w-4" />
              </GlowButton>
            </Link>
          </div>
        </GlassPanel>
      </div>

      {/* User-Created Startups List */}
      <div className="space-y-3">
        <h2 className="text-base font-bold text-[#172C2B]">Your Created Startups ({startups.length})</h2>
        {startups.length === 0 ? (
          <GlassPanel className="p-6 text-center text-sm text-[#6F8582]">
            No custom startups created yet. Launch Startup Idea Studio above to design your first venture.
          </GlassPanel>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {startups.map((item) => (
              <GlassPanel key={item.startup.id} className="flex flex-col justify-between space-y-4 p-5">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <Badge
                      variant={
                        item.startup.status === 'active'
                          ? 'emerald'
                          : item.startup.status === 'draft'
                            ? 'amber'
                            : 'slate'
                      }
                    >
                      {item.startup.status}
                    </Badge>
                    <span className="text-xs font-medium text-[#087F80]">{item.industry_config.name}</span>
                  </div>
                  <h3 className="mt-2 text-lg font-bold text-[#172C2B]">{item.startup.name}</h3>
                  <p className="mt-1 line-clamp-2 text-xs text-[#6F8582]">{item.startup.idea_summary}</p>
                  <p className="mt-2 text-xs text-[#172C2B]">
                    Capital: <strong>{formatINR(item.startup.initial_capital)}</strong> · Market:{' '}
                    {item.startup.geographic_market} · Model: {item.startup.revenue_model}
                  </p>
                </div>

                <div className="flex flex-wrap gap-2 border-t border-[#C9E4DE] pt-3">
                  {item.active_session_id ? (
                    <Link to={`/sessions/${item.active_session_id}/hub`}>
                      <GlowButton>
                        <span>Open Workspace</span>
                        <ArrowRight className="h-4 w-4" />
                      </GlowButton>
                    </Link>
                  ) : item.startup.status === 'draft' ? (
                    <GlowButton
                      type="button"
                      disabled={approveMutation.isPending}
                      onClick={() => approveMutation.mutate(item.startup.id)}
                    >
                      <span>Approve &amp; Launch</span>
                    </GlowButton>
                  ) : null}

                  {item.startup.status === 'active' ? (
                    <GlowButton
                      type="button"
                      variant="secondary"
                      onClick={() => statusMutation.mutate({ id: item.startup.id, status: 'archived' })}
                    >
                      <Archive className="h-4 w-4" />
                      <span>Archive</span>
                    </GlowButton>
                  ) : item.startup.status === 'archived' ? (
                    <GlowButton
                      type="button"
                      variant="secondary"
                      onClick={() => statusMutation.mutate({ id: item.startup.id, status: 'active' })}
                    >
                      <RotateCcw className="h-4 w-4" />
                      <span>Reopen</span>
                    </GlowButton>
                  ) : null}
                </div>
              </GlassPanel>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
