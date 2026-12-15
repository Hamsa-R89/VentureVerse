import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Award, BookOpen, Edit3, Save, Sparkles } from 'lucide-react';
import { aiApi, reflectionApi } from '../api/services';
import {
  Badge,
  Card,
  ErrorBanner,
  LoadingBlock,
  SuccessBanner,
} from '../components/ui/Primitives';
import { formatDateTime, formatLabel } from '../lib/format';
import type { LearningEvaluationRecord, ReflectionRecord } from '../types/api';

export function ReflectionsPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();

  const [editingId, setEditingId] = useState<string | null>(null);
  const [decisionMade, setDecisionMade] = useState('');
  const [decisionReasoning, setDecisionReasoning] = useState('');
  const [expectedOutcome, setExpectedOutcome] = useState('');
  const [actualOutcome, setActualOutcome] = useState('');
  const [keyLearning, setKeyLearning] = useState('');
  const [nextTimeChange, setNextTimeChange] = useState('');
  const [notice, setNotice] = useState<string | null>(null);

  const reflectionsQuery = useQuery({
    queryKey: ['reflections', sessionId],
    queryFn: () => reflectionApi.list(sessionId!),
    enabled: Boolean(sessionId),
  });

  const evaluationsQuery = useQuery({
    queryKey: ['ai-evaluations', sessionId],
    queryFn: () => aiApi.listEvaluations(sessionId!, true),
    enabled: Boolean(sessionId),
  });

  const saveReflectionMutation = useMutation({
    mutationFn: () =>
      editingId
        ? reflectionApi.update(editingId, {
            decision_made: decisionMade.trim(),
            decision_reasoning: decisionReasoning.trim(),
            expected_outcome: expectedOutcome.trim(),
            actual_outcome: actualOutcome.trim(),
            key_learning: keyLearning.trim(),
            next_time_change: nextTimeChange.trim(),
          })
        : reflectionApi.create(sessionId!, {
            decision_made: decisionMade.trim(),
            decision_reasoning: decisionReasoning.trim(),
            expected_outcome: expectedOutcome.trim(),
            actual_outcome: actualOutcome.trim(),
            key_learning: keyLearning.trim(),
            next_time_change: nextTimeChange.trim(),
          }),
    onSuccess: async (saved) => {
      setNotice(
        editingId
          ? `Reflection updated (Revision ${saved.revision_number}; prior version archived).`
          : 'Learner reflection saved to PostgreSQL.',
      );
      setEditingId(null);
      setDecisionMade('');
      setDecisionReasoning('');
      setExpectedOutcome('');
      setActualOutcome('');
      setKeyLearning('');
      setNextTimeChange('');
      await queryClient.invalidateQueries({ queryKey: ['reflections', sessionId] });
    },
  });

  const evaluateReflectionMutation = useMutation({
    mutationFn: (ref: ReflectionRecord) =>
      aiApi.evaluate(sessionId!, {
        evaluation_scope: 'session_final',
        reflection_id: ref.id,
        learner_submission: [
          `Decision: ${ref.decision_made}`,
          `Rationale: ${ref.decision_reasoning}`,
          `Expected: ${ref.expected_outcome}`,
          `Actual: ${ref.actual_outcome}`,
          `Key Learning: ${ref.key_learning}`,
          `Next Time: ${ref.next_time_change}`,
        ].join(' | '),
      }),
    onSuccess: async (res) => {
      setNotice(
        `Learning Evaluator completed (v${res.evaluation.evaluation_version}): ${res.evaluation.score}/100 — ${formatLabel(
          res.evaluation.mastery_level,
        )}.`,
      );
      await queryClient.invalidateQueries({ queryKey: ['ai-evaluations', sessionId] });
    },
  });

  function startEdit(ref: ReflectionRecord) {
    setEditingId(ref.id);
    setDecisionMade(ref.decision_made);
    setDecisionReasoning(ref.decision_reasoning);
    setExpectedOutcome(ref.expected_outcome);
    setActualOutcome(ref.actual_outcome);
    setKeyLearning(ref.key_learning);
    setNextTimeChange(ref.next_time_change);
  }

  if (reflectionsQuery.isLoading || evaluationsQuery.isLoading) {
    return <LoadingBlock label="Loading reflections and rubric evaluations..." />;
  }

  const reflections = reflectionsQuery.data ?? [];
  const evaluations = evaluationsQuery.data ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="border-b border-[#C9E4DE] pb-5">
        <Badge variant="indigo">
          <BookOpen className="h-3.5 w-3.5" />
          <span>Learner Reflections & Rubric Evaluation</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">Reflect & Earn Rubric-Based Mastery</h1>
        <p className="mt-1 text-sm text-[#6F8582]">
          Document your decisions, outcomes, and learnings. Submit reflections to the real Gemini Learning Evaluator across all 5 VentureVerse rubric criteria.
        </p>
      </div>

      {notice ? <SuccessBanner message={notice} /> : null}
      {saveReflectionMutation.error ? <ErrorBanner error={saveReflectionMutation.error} /> : null}
      {evaluateReflectionMutation.error ? (
        <ErrorBanner error={evaluateReflectionMutation.error} title="Learning Evaluator request failed" />
      ) : null}

      {/* Reflection Form */}
      <Card className="p-6">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-[#172C2B]">
            {editingId ? 'Edit Reflection (Preserves Revision History)' : 'Submit New Learner Reflection'}
          </h2>
          {editingId ? (
            <button
              type="button"
              onClick={() => setEditingId(null)}
              className="text-xs font-semibold text-[#6F8582] hover:text-[#172C2B]"
            >
              Cancel edit
            </button>
          ) : null}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            setNotice(null);
            saveReflectionMutation.mutate();
          }}
          className="grid gap-4 sm:grid-cols-2"
        >
          {[
            { id: 'ref-made', label: '1. What decision did you make?', val: decisionMade, set: setDecisionMade },
            { id: 'ref-why', label: '2. Why did you make it?', val: decisionReasoning, set: setDecisionReasoning },
            { id: 'ref-exp', label: '3. What outcome did you expect?', val: expectedOutcome, set: setExpectedOutcome },
            { id: 'ref-act', label: '4. What actually happened?', val: actualOutcome, set: setActualOutcome },
            { id: 'ref-lrn', label: '5. What did you learn?', val: keyLearning, set: setKeyLearning },
            { id: 'ref-nxt', label: '6. What would you change next time?', val: nextTimeChange, set: setNextTimeChange },
          ].map((field) => (
            <div key={field.id}>
              <label htmlFor={field.id} className="block text-xs font-semibold text-[#172C2B]">
                {field.label}
              </label>
              <textarea
                id={field.id}
                required
                minLength={10}
                rows={3}
                value={field.val}
                onChange={(e) => field.set(e.target.value)}
                placeholder="Minimum 10 characters..."
                className="mt-1 w-full rounded-lg border border-[#C9E4DE] px-3 py-2 text-sm"
              />
            </div>
          ))}

          <div className="sm:col-span-2">
            <button
              type="submit"
              disabled={saveReflectionMutation.isPending}
              className="inline-flex items-center gap-2 rounded-lg bg-[#FFFFFF] px-5 py-2.5 text-sm font-semibold text-[#172C2B] hover:bg-indigo-700 disabled:opacity-60"
            >
              <Save className="h-4 w-4" />
              <span>
                {saveReflectionMutation.isPending
                  ? 'Saving Reflection...'
                  : editingId
                    ? 'Save Updated Revision'
                    : 'Save Reflection'}
              </span>
            </button>
          </div>
        </form>
      </Card>

      {/* Persisted Reflections */}
      <Card className="p-6">
        <h2 className="text-lg font-semibold text-[#172C2B]">Saved Reflections ({reflections.length})</h2>
        <div className="mt-4 space-y-4">
          {reflections.length === 0 ? (
            <p className="text-sm text-[#6F8582]">No reflections submitted yet for this session.</p>
          ) : (
            reflections.map((ref) => (
              <div key={ref.id} className="rounded-xl border border-[#C9E4DE] p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Badge variant="slate">Revision {ref.revision_number}</Badge>
                    <span className="text-xs text-[#6F8582]">{formatDateTime(ref.updated_at)}</span>
                  </div>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => startEdit(ref)}
                      className="inline-flex items-center gap-1 rounded-lg border border-[#C9E4DE] px-3 py-1.5 text-xs font-semibold text-[#172C2B] hover:bg-[#FFFFFF]"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                      <span>Edit</span>
                    </button>
                    <button
                      type="button"
                      disabled={evaluateReflectionMutation.isPending}
                      onClick={() => {
                        setNotice(null);
                        evaluateReflectionMutation.mutate(ref);
                      }}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-[#FFFFFF] px-3 py-1.5 text-xs font-semibold text-[#172C2B] hover:bg-indigo-700 disabled:opacity-60"
                    >
                      <Sparkles className="h-3.5 w-3.5" />
                      <span>{evaluateReflectionMutation.isPending ? 'Evaluating...' : 'Evaluate with Gemini AI'}</span>
                    </button>
                  </div>
                </div>
                <div className="mt-3 grid gap-2 text-xs text-[#172C2B] sm:grid-cols-2">
                  <p><strong>Decision:</strong> {ref.decision_made}</p>
                  <p><strong>Reasoning:</strong> {ref.decision_reasoning}</p>
                  <p><strong>Expected:</strong> {ref.expected_outcome}</p>
                  <p><strong>Actual:</strong> {ref.actual_outcome}</p>
                  <p><strong>Learning:</strong> {ref.key_learning}</p>
                  <p><strong>Next Time:</strong> {ref.next_time_change}</p>
                </div>
              </div>
            ))
          )}
        </div>
      </Card>

      {/* Persisted Rubric Evaluations */}
      <Card className="p-6">
        <div className="flex items-center gap-2">
          <Award className="h-5 w-5 text-[#087F80]" />
          <h2 className="text-lg font-semibold text-[#172C2B]">
            Rubric Evaluations ({evaluations.length})
          </h2>
        </div>
        <div className="mt-4 space-y-4">
          {evaluations.length === 0 ? (
            <p className="text-sm text-[#6F8582]">
              No evaluations yet. Click &ldquo;Evaluate with Gemini AI&rdquo; on any saved reflection above.
            </p>
          ) : (
            evaluations.map((ev: LearningEvaluationRecord) => (
              <div key={ev.id} className="rounded-xl border border-[#C9E4DE] p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-lg font-bold text-[#172C2B] tabular-nums">{ev.score}/100</span>
                    <Badge variant={ev.mastery_level === 'mastery' ? 'emerald' : 'indigo'}>
                      {formatLabel(ev.mastery_level)}
                    </Badge>
                    <Badge variant="slate">v{ev.evaluation_version}</Badge>
                    {!ev.is_latest ? <Badge variant="amber">Superseded</Badge> : null}
                  </div>
                  <span className="text-xs text-[#6F8582]">{formatDateTime(ev.created_at)}</span>
                </div>

                {ev.rubric_breakdown.score_reasoning ? (
                  <p className="mt-2.5 text-sm text-[#172C2B]">{ev.rubric_breakdown.score_reasoning}</p>
                ) : null}

                {/* 5 Rubric Criteria */}
                {ev.rubric_breakdown.criteria_scores ? (
                  <div className="mt-4 grid gap-2 sm:grid-cols-5">
                    {Object.entries(ev.rubric_breakdown.criteria_scores).map(([k, v]) => (
                      <div key={k} className="rounded-lg bg-[#FFFFFF] p-2.5 text-center ring-1 ring-white/10">
                        <p className="text-[11px] font-medium text-[#6F8582]">{formatLabel(k)}</p>
                        <p className="mt-0.5 text-sm font-bold text-[#172C2B] tabular-nums">{v} / 20</p>
                      </div>
                    ))}
                  </div>
                ) : null}

                {/* 3 Progress Dimensions */}
                {ev.rubric_breakdown.progress_dimensions ? (
                  <div className="mt-3 grid gap-2 sm:grid-cols-3">
                    {Object.entries(ev.rubric_breakdown.progress_dimensions).map(([k, v]) => (
                      <div key={k} className="rounded-lg bg-[#DDF8F2] p-2.5 text-xs">
                        <span className="font-medium text-[#172C2B]">{formatLabel(k)}:</span>{' '}
                        <strong className="text-[#087F80] tabular-nums">{v}%</strong>
                      </div>
                    ))}
                  </div>
                ) : null}

                {ev.improvements ? (
                  <p className="mt-3 text-xs text-[#6F8582]">
                    <strong>Recommended improvements:</strong> {ev.improvements}
                  </p>
                ) : null}
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
}
