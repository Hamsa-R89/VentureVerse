import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { HelpCircle, Lightbulb, MessageSquare, Send } from 'lucide-react';
import { aiApi } from '../api/services';
import { Badge, Card, ErrorBanner, InfoCallout, LoadingBlock } from '../components/ui/Primitives';
import { formatDateTime } from '../lib/format';
import type { BusinessMentorResponse } from '../types/api';

type FocusArea = 'general' | 'finance' | 'marketing' | 'operations' | 'hr' | 'technology' | 'crisis';

export function BusinessMentorPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const queryClient = useQueryClient();

  const [question, setQuestion] = useState('');
  const [focusArea, setFocusArea] = useState<FocusArea>('general');
  const [latestResponse, setLatestResponse] = useState<BusinessMentorResponse | null>(null);

  const historyQuery = useQuery({
    queryKey: ['ai-interactions', sessionId, 'mentor'],
    queryFn: () => aiApi.listInteractions(sessionId!, 'mentor'),
    enabled: Boolean(sessionId),
  });

  const askMutation = useMutation({
    mutationFn: () => aiApi.askMentor(sessionId!, { question: question.trim(), focus_area: focusArea }),
    onSuccess: async (res) => {
      setLatestResponse(res);
      setQuestion('');
      await queryClient.invalidateQueries({ queryKey: ['ai-interactions', sessionId, 'mentor'] });
    },
  });

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div className="border-b border-[#C9E4DE] pb-5">
        <Badge variant="indigo">
          <MessageSquare className="h-3.5 w-3.5" />
          <span>Socratic Business Mentor · Live Gemini AI</span>
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#172C2B]">Ask Your Business Mentor</h1>
        <p className="mt-1 text-sm text-[#6F8582]">
          Get Socratic coaching, trade-off analysis, and contextual hints grounded strictly in your persisted QuickBite business state. The mentor cannot modify simulation state.
        </p>
      </div>

      <InfoCallout title="Grounding Guarantee">
        Cited actual metrics come directly from your PostgreSQL session records, while forward-looking hypotheses are explicitly labeled under Educational Assumptions.
      </InfoCallout>

      <Card className="p-6">
        {askMutation.error ? (
          <div className="mb-4">
            <ErrorBanner error={askMutation.error} title="Business Mentor AI unavailable" />
          </div>
        ) : null}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            askMutation.mutate();
          }}
          className="space-y-4"
        >
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="sm:col-span-1">
              <label htmlFor="mentor-focus" className="block text-xs font-semibold uppercase text-[#6F8582]">
                Focus Area
              </label>
              <select
                id="mentor-focus"
                value={focusArea}
                onChange={(e) => setFocusArea(e.target.value as FocusArea)}
                className="mt-1 w-full rounded-lg border border-[#C9E4DE] px-3 py-2 text-sm"
              >
                <option value="general">General Strategy</option>
                <option value="finance">Finance & Cash Flow</option>
                <option value="marketing">Marketing & CAC</option>
                <option value="operations">Operations & Delivery</option>
                <option value="hr">Team & HR</option>
                <option value="technology">Technology</option>
                <option value="crisis">Crisis Management</option>
              </select>
            </div>
            <div className="sm:col-span-2">
              <label htmlFor="mentor-q" className="block text-xs font-semibold uppercase text-[#6F8582]">
                Your Question
              </label>
              <input
                id="mentor-q"
                type="text"
                required
                minLength={5}
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="e.g., Should I invest in delivery capacity before launching my ₹1,00,000 campaign?"
                className="mt-1 w-full rounded-lg border border-[#C9E4DE] px-3 py-2 text-sm"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={askMutation.isPending}
            className="inline-flex items-center gap-2 rounded-full bg-[#087F80] px-5 py-2.5 text-sm font-semibold text-[#073B3A] font-bold hover:bg-[#12B8AE] disabled:opacity-60"
          >
            <Send className="h-4 w-4" />
            <span>{askMutation.isPending ? 'Consulting Gemini Mentor...' : 'Ask Business Mentor'}</span>
          </button>
        </form>
      </Card>

      {latestResponse ? (
        <Card className="space-y-5 p-6">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#C9E4DE] pb-3">
            <Badge variant="indigo">Socratic Coaching · Turn {latestResponse.turn_number}</Badge>
            <span className="text-xs text-[#6F8582]">
              {latestResponse.metadata.provider_model} · {latestResponse.metadata.latency_ms}ms
              {latestResponse.metadata.tokens_used ? ` · ${latestResponse.metadata.tokens_used} tokens` : ''}
            </span>
          </div>

          <p className="text-sm leading-relaxed text-[#172C2B]">{latestResponse.guidance.socratic_guidance}</p>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-[#12B8AE]/45 bg-[#DDF8F2] p-4">
              <p className="text-xs font-bold uppercase tracking-wide text-[#087F80]">
                Cited Actual Persisted Metrics
              </p>
              {Object.keys(latestResponse.guidance.cited_actual_metrics).length === 0 ? (
                <p className="mt-2 text-xs text-[#6F8582]">No specific metrics cited in this turn.</p>
              ) : (
                <dl className="mt-2 space-y-1.5 text-xs">
                  {Object.entries(latestResponse.guidance.cited_actual_metrics).map(([k, v]) => (
                    <div key={k} className="flex justify-between gap-2">
                      <dt className="font-medium text-[#172C2B]">{k}</dt>
                      <dd className="font-bold text-[#172C2B] tabular-nums">{v}</dd>
                    </div>
                  ))}
                </dl>
              )}
            </div>

            <div className="rounded-xl border border-[#12B8AE]/45 bg-[#DDF8F2] p-4">
              <p className="text-xs font-bold uppercase tracking-wide text-[#087F80]">
                Educational Assumptions (Non-Authoritative)
              </p>
              {latestResponse.guidance.educational_assumptions.length === 0 ? (
                <p className="mt-2 text-xs text-[#6F8582]">No additional educational assumptions listed.</p>
              ) : (
                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#172C2B]">
                  {latestResponse.guidance.educational_assumptions.map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-[#C9E4DE] p-4">
              <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-[#172C2B]">
                <Lightbulb className="h-4 w-4 text-[#087F80]" />
                <span>Trade-offs & Hints</span>
              </div>
              <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#172C2B]">
                {latestResponse.guidance.tradeoffs_highlighted.map((t, i) => (
                  <li key={`t-${i}`}>{t}</li>
                ))}
                {latestResponse.guidance.hints.map((h, i) => (
                  <li key={`h-${i}`}>{h}</li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-[#C9E4DE] p-4">
              <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-[#172C2B]">
                <HelpCircle className="h-4 w-4 text-[#087F80]" />
                <span>Follow-up Questions to Consider</span>
              </div>
              <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#172C2B]">
                {latestResponse.guidance.follow_up_questions.map((q, i) => (
                  <li key={i}>{q}</li>
                ))}
              </ul>
            </div>
          </div>
        </Card>
      ) : null}

      <Card className="p-6">
        <h2 className="text-base font-semibold text-[#172C2B]">
          Persisted Mentor History ({historyQuery.data?.length ?? 0})
        </h2>
        {historyQuery.isLoading ? (
          <div className="mt-3">
            <LoadingBlock label="Loading mentor history..." />
          </div>
        ) : (
          <div className="mt-3 space-y-2.5">
            {(historyQuery.data ?? []).length === 0 ? (
              <p className="text-sm text-[#6F8582]">No mentor questions asked in this session yet.</p>
            ) : (
              (historyQuery.data ?? []).map((item) => (
                <div key={item.id} className="rounded-lg border border-[#C9E4DE] p-3 text-xs">
                  <p className="font-semibold text-[#172C2B]">{item.user_prompt}</p>
                  <p className="mt-1 text-[11px] text-[#6F8582]">
                    Turn {item.turn_number} · {item.provider_model} · {formatDateTime(item.created_at)}
                  </p>
                </div>
              ))
            )}
          </div>
        )}
      </Card>
    </div>
  );
}
