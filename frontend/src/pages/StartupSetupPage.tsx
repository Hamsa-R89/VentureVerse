import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Building2, Rocket } from 'lucide-react';
import { scenarioApi, sessionApi } from '../api/services';
import { IsometricScene } from '../components/3d/IsometricScene';
import {
  Badge,
  ErrorBanner,
  GlassPanel,
  GlowButton,
  LoadingBlock,
  MetricTile,
} from '../components/ui/Primitives';
import { formatINR, formatLabel } from '../lib/format';

export function StartupSetupPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const scenarioQuery = useQuery({
    queryKey: ['scenario', 'quickbite-bengaluru'],
    queryFn: () => scenarioApi.getScenario('quickbite-bengaluru'),
  });

  const createMutation = useMutation({
    mutationFn: () => sessionApi.create('quickbite-bengaluru'),
    onSuccess: async (session) => {
      await queryClient.invalidateQueries({ queryKey: ['sessions'] });
      navigate(`/sessions/${session.id}/hub`);
    },
  });

  if (scenarioQuery.isLoading) {
    return <LoadingBlock label="Loading QuickBite Bengaluru startup configuration..." />;
  }

  if (scenarioQuery.error || !scenarioQuery.data) {
    return <ErrorBanner error={scenarioQuery.error} onRetry={() => void scenarioQuery.refetch()} />;
  }

  const sc = scenarioQuery.data;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 border-b border-[#C9E4DE] pb-5 sm:flex-row sm:items-end">
        <div>
          <Badge variant="indigo">
            <Rocket className="h-3.5 w-3.5" />
            <span>Startup Setup & Scenario Briefing</span>
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">{sc.title}</h1>
          <p className="mt-1 text-sm text-[#6F8582]">{sc.description}</p>
        </div>

        <GlowButton
          type="button"
          disabled={createMutation.isPending}
          onClick={() => createMutation.mutate()}
        >
          <Rocket className="h-4 w-4" />
          <span>{createMutation.isPending ? 'Initializing Session...' : 'Launch New QuickBite Session'}</span>
        </GlowButton>
      </div>

      {createMutation.error ? <ErrorBanner error={createMutation.error} /> : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricTile label="Starting Capital" value={formatINR(sc.initial_capital)} tone="positive" />
        <MetricTile label="Industry & City" value={sc.industry} subtext={sc.city} />
        <MetricTile label="Simulation Horizon" value={`${sc.total_turns} Turns`} subtext={formatLabel(sc.difficulty_level)} />
        <MetricTile label="Departments" value={`${sc.departments.length} Active`} subtext={`${sc.missions.length} ordered missions`} />
      </div>

      <IsometricScene height={360} title="QuickBite Bengaluru — 3D Startup Campus Preview" />

      <GlassPanel className="p-6">
        <div className="mb-4 flex items-center gap-2">
          <Building2 className="h-5 w-5 text-[#087F80]" />
          <h2 className="text-lg font-semibold text-[#172C2B]">Five Persisted Business Departments</h2>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {sc.departments.map((d) => (
            <div key={d.id} className="rounded-xl border border-[#C9E4DE] bg-[#FFFFFF] p-4">
              <p className="text-sm font-bold text-[#172C2B]">{d.name}</p>
              <p className="mt-1 text-xs text-[#6F8582]">{d.description}</p>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {d.kpis_owned.slice(0, 3).map((kpi) => (
                  <Badge key={kpi} variant="slate">
                    {kpi}
                  </Badge>
                ))}
              </div>
            </div>
          ))}
        </div>
      </GlassPanel>
    </div>
  );
}
