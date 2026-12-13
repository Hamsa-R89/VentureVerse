import { useMemo, useState } from 'react';
import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Background,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  type Connection,
  type Edge,
  type Node,
} from '@xyflow/react';
import { CheckCircle2, Network, Send, Sparkles, XCircle } from 'lucide-react';
import { aiApi, scenarioApi, sessionApi } from '../api/services';
import { Badge, Card, ErrorBanner, LoadingBlock } from '../components/ui/Primitives';
import { formatDateTime, formatLabel } from '../lib/format';
import type { BusinessConcept, ConceptConnectionResponse } from '../types/api';

const DEPT_COLORS: Record<string, string> = {
  marketing: '#4f46e5',
  finance: '#059669',
  operations: '#d97706',
  hr: '#db2777',
  technology: '#0284c7',
};

export function ConnectTheDotsPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();

  const [deptFilter, setDeptFilter] = useState<string>('all');
  const [sourceSlug, setSourceSlug] = useState<string>('');
  const [targetSlug, setTargetSlug] = useState<string>('');
  const [explanation, setExplanation] = useState<string>('');
  const [selectedConcept, setSelectedConcept] = useState<BusinessConcept | null>(null);
  const [latestFeedback, setLatestFeedback] = useState<ConceptConnectionResponse | null>(null);

  const sessionQuery = useQuery({
    queryKey: ['session', sessionId],
    queryFn: () => sessionApi.get(sessionId!),
    enabled: Boolean(sessionId),
  });

  const scenarioSlug = sessionQuery.data?.scenario_slug || 'quickbite-bengaluru';

  const graphQuery = useQuery({
    queryKey: ['concept-graph', scenarioSlug],
    queryFn: () => scenarioApi.getConceptGraph(scenarioSlug),
    enabled: Boolean(scenarioSlug),
  });

  const historyQuery = useQuery({
    queryKey: ['ai-interactions', sessionId, 'concept_connector'],
    queryFn: () => aiApi.listInteractions(sessionId!, 'concept_connector'),
    enabled: Boolean(sessionId),
  });

  const submitMutation = useMutation({
    mutationFn: () =>
      aiApi.connectConcepts(sessionId!, {
        source_concept_slug: sourceSlug,
        target_concept_slug: targetSlug,
        learner_explanation: explanation.trim(),
      }),
    onSuccess: async (res) => {
      setLatestFeedback(res);
      setExplanation('');
      await queryClient.invalidateQueries({ queryKey: ['ai-interactions', sessionId, 'concept_connector'] });
    },
  });

  const graph = graphQuery.data;

  const filteredConcepts = useMemo(() => {
    if (!graph) return [];
    if (deptFilter === 'all') return graph.concepts;
    return graph.concepts.filter((c) => c.department_slug === deptFilter);
  }, [graph, deptFilter]);

  const { nodes, edges } = useMemo(() => {
    if (!graph) return { nodes: [] as Node[], edges: [] as Edge[] };
    const visibleSlugs = new Set(filteredConcepts.map((c) => c.slug));
    const cols = 4;

    const rfNodes: Node[] = filteredConcepts.map((concept, idx) => {
      const col = idx % cols;
      const row = Math.floor(idx / cols);
      const color = DEPT_COLORS[concept.department_slug || ''] || '#475569';
      const isSelected = concept.slug === sourceSlug || concept.slug === targetSlug;

      return {
        id: concept.slug,
        position: { x: col * 240 + 20, y: row * 125 + 20 },
        data: { label: `${concept.name}${concept.department_slug ? ` (${formatLabel(concept.department_slug)})` : ''}` },
        style: {
          background: isSelected ? '#23204a' : '#18243a',
          border: `2px solid ${isSelected ? '#4f46e5' : color}`,
          borderRadius: 12,
          padding: '10px 14px',
          fontSize: 12,
          fontWeight: 600,
          color: '#f5f7ff',
          width: 205,
        },
      };
    });

    const rfEdges: Edge[] = graph.concept_relationships
      .filter((rel) => visibleSlugs.has(rel.source_concept_slug) && visibleSlugs.has(rel.target_concept_slug))
      .map((rel) => ({
        id: rel.id,
        source: rel.source_concept_slug,
        target: rel.target_concept_slug,
        label: formatLabel(rel.relationship_type),
        animated: false,
        style: { stroke: '#64748b', strokeWidth: 1.5 },
        labelStyle: { fontSize: 10, fill: '#475569' },
        markerEnd: { type: MarkerType.ArrowClosed, color: '#64748b' },
      }));

    return { nodes: rfNodes, edges: rfEdges };
  }, [graph, filteredConcepts, sourceSlug, targetSlug]);

  if (graphQuery.isLoading || sessionQuery.isLoading) {
    return <LoadingBlock label="Loading QuickBite concept dependency graph..." />;
  }

  if (graphQuery.error) {
    return <ErrorBanner error={graphQuery.error} onRetry={() => void graphQuery.refetch()} />;
  }

  const concepts = graph?.concepts ?? [];
  const departments = graph?.departments ?? [];

  function handleConnect(conn: Connection) {
    if (conn.source) setSourceSlug(conn.source);
    if (conn.target) setTargetSlug(conn.target);
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 border-b border-white/10 pb-5 sm:flex-row sm:items-end">
        <div>
          <Badge variant="indigo">
            <Network className="h-3.5 w-3.5" />
            <span>Connect the Dots · Interactive Concept Map</span>
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-[#F5F7FF]">QuickBite Business Concept Graph</h1>
          <p className="mt-1 text-sm text-[#9BA9C2]">
            Click or drag between concept nodes to propose a causal relationship, then submit your explanation to the live Gemini Concept Connector.
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => setDeptFilter('all')}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
              deptFilter === 'all' ? 'bg-[#8B7CFF] text-[#0B1020] text-white' : 'bg-[#111A2E]/80 text-[#CBD5E1] ring-1 ring-white/10'
            }`}
          >
            All ({concepts.length})
          </button>
          {departments.map((d) => (
            <button
              key={d.id}
              type="button"
              onClick={() => setDeptFilter(d.slug)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                deptFilter === d.slug ? 'bg-indigo-600 text-white' : 'bg-[#111A2E]/80 text-[#CBD5E1] ring-1 ring-white/10'
              }`}
            >
              {d.name}
            </button>
          ))}
        </div>
      </div>

      {/* Interactive React Flow Canvas */}
      <Card className="overflow-hidden">
        <div className="h-[440px] w-full bg-[#0B1020]/70">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            fitView
            onConnect={handleConnect}
            onNodeClick={(_evt, node) => {
              const found = concepts.find((c) => c.slug === node.id) ?? null;
              setSelectedConcept(found);
              if (!sourceSlug) {
                setSourceSlug(node.id);
              } else if (!targetSlug && node.id !== sourceSlug) {
                setTargetSlug(node.id);
              }
            }}
          >
            <Background gap={18} color="#1e293b" />
            <Controls />
            <MiniMap pannable zoomable />
          </ReactFlow>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-5">
        {/* Propose & Submit Connection Form */}
        <Card className="p-6 lg:col-span-3">
          <div className="mb-4 flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-[#8B7CFF]" />
            <h2 className="text-lg font-semibold text-[#F5F7FF]">Submit Concept Connection</h2>
          </div>

          {submitMutation.error ? (
            <div className="mb-4">
              <ErrorBanner error={submitMutation.error} title="Concept Connector feedback unavailable" />
            </div>
          ) : null}

          <form
            onSubmit={(e) => {
              e.preventDefault();
              submitMutation.mutate();
            }}
            className="space-y-4"
          >
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="cc-source" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
                  Source concept
                </label>
                <select
                  id="cc-source"
                  required
                  value={sourceSlug}
                  onChange={(e) => setSourceSlug(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 px-3 py-2 text-sm"
                >
                  <option value="">Select source concept...</option>
                  {concepts.map((c) => (
                    <option key={c.id} value={c.slug}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="cc-target" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
                  Target concept
                </label>
                <select
                  id="cc-target"
                  required
                  value={targetSlug}
                  onChange={(e) => setTargetSlug(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 px-3 py-2 text-sm"
                >
                  <option value="">Select target concept...</option>
                  {concepts.map((c) => (
                    <option key={c.id} value={c.slug}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label htmlFor="cc-exp" className="block text-xs font-semibold uppercase tracking-wide text-[#9BA9C2]">
                Explain how these concepts affect each other in QuickBite
              </label>
              <textarea
                id="cc-exp"
                required
                minLength={15}
                rows={4}
                value={explanation}
                onChange={(e) => setExplanation(e.target.value)}
                placeholder="Explain the causal mechanism and business trade-off (minimum 15 characters)..."
                className="mt-1 w-full rounded-lg border border-white/15 px-3 py-2 text-sm"
              />
            </div>

            <button
              type="submit"
              disabled={submitMutation.isPending || !sourceSlug || !targetSlug || sourceSlug === targetSlug}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <Send className="h-4 w-4" />
              <span>
                {submitMutation.isPending
                  ? 'Evaluating with Gemini Concept Connector...'
                  : 'Submit for Concept Connector Feedback'}
              </span>
            </button>
          </form>

          {/* Real Gemini Concept Connector Feedback */}
          {latestFeedback ? (
            <div className="mt-6 space-y-4 rounded-xl border border-[#8B7CFF]/35 bg-[#8B7CFF]/15 p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  {latestFeedback.feedback.is_connection_accurate ? (
                    <Badge variant="emerald">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      <span>Accurate Connection</span>
                    </Badge>
                  ) : (
                    <Badge variant="amber">
                      <XCircle className="h-3.5 w-3.5" />
                      <span>Needs Refinement</span>
                    </Badge>
                  )}
                  <span className="text-xs font-semibold text-[#CBD5E1]">
                    {formatLabel(latestFeedback.source_concept_slug)} → {formatLabel(latestFeedback.target_concept_slug)}
                  </span>
                </div>
                <span className="text-[11px] text-[#9BA9C2]">
                  Model: {latestFeedback.metadata.provider_model || 'Gemini'} · {latestFeedback.metadata.latency_ms}ms
                </span>
              </div>

              <div className="space-y-2 text-sm text-[#E2E8F0]">
                <p>
                  <strong>Assessment:</strong> {latestFeedback.feedback.accuracy_assessment}
                </p>
                <p>
                  <strong>Relationship Explanation:</strong> {latestFeedback.feedback.relationship_explanation}
                </p>
              </div>

              {latestFeedback.feedback.missing_or_weak_links.length > 0 ? (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#F6B94B]">
                    Missing or Weak Links
                  </p>
                  <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-[#CBD5E1]">
                    {latestFeedback.feedback.missing_or_weak_links.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                </div>
              ) : null}

              {latestFeedback.feedback.improvement_suggestions.length > 0 ? (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#C4B5FD]">
                    Improvement Suggestions
                  </p>
                  <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-[#CBD5E1]">
                    {latestFeedback.feedback.improvement_suggestions.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </div>
          ) : null}
        </Card>

        {/* Concept Inspector & Persisted History */}
        <div className="space-y-6 lg:col-span-2">
          <Card className="p-5">
            <h2 className="text-sm font-bold uppercase tracking-wide text-[#9BA9C2]">
              Selected Concept Inspector
            </h2>
            {selectedConcept ? (
              <div className="mt-3 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-base font-bold text-[#F5F7FF]">{selectedConcept.name}</h3>
                  <Badge variant="slate">{formatLabel(selectedConcept.category)}</Badge>
                </div>
                <p className="text-sm text-[#CBD5E1]">{selectedConcept.summary}</p>
                {selectedConcept.formula_expression ? (
                  <p className="rounded-lg bg-white/10 p-2 font-mono text-xs text-[#E2E8F0]">
                    {selectedConcept.formula_expression}
                  </p>
                ) : null}
              </div>
            ) : (
              <p className="mt-2 text-sm text-[#9BA9C2]">
                Click any node in the React Flow graph to inspect its definition and formula.
              </p>
            )}
          </Card>

          <Card className="p-5">
            <h2 className="text-sm font-bold uppercase tracking-wide text-[#9BA9C2]">
              Persisted Connection History ({historyQuery.data?.length ?? 0})
            </h2>
            <div className="mt-3 space-y-2.5 max-h-72 overflow-y-auto">
              {(historyQuery.data ?? []).length === 0 ? (
                <p className="text-xs text-[#9BA9C2]">
                  No saved concept connections yet. Submit one to persist it to PostgreSQL.
                </p>
              ) : (
                (historyQuery.data ?? []).map((item) => (
                  <div key={item.id} className="rounded-lg border border-white/10 p-3 text-xs">
                    <p className="font-semibold text-[#F5F7FF]">{item.user_prompt}</p>
                    <p className="mt-1 text-[11px] text-[#9BA9C2]">
                      Turn {item.turn_number} · {item.provider_model} · {formatDateTime(item.created_at)}
                    </p>
                  </div>
                ))
              )}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
