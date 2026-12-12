# VentureVerse — Phase 7: AI Intelligence System & Rubric Design

## 1. Architecture

```mermaid
flowchart TD
    Client["Authenticated Learner API Call"] --> API["/api/v1/ai/* (Rate Limited + JWT Auth)"]
    API --> Orch["CentralAIOrchestrator (Ownership + Routing)"]
    Orch --> Ctx["Read-Only Context Builder (PostgreSQL)"]
    Orch --> CC["ConceptConnectorAgent"]
    Orch --> BM["BusinessMentorAgent"]
    Orch --> LE["LearningEvaluatorAgent"]
    CC --> Gem["GeminiProvider (google-genai SDK, Timeout, Retries, Pydantic JSON)"]
    BM --> Gem
    LE --> Gem
    Orch --> DB["Persist agent_interactions & learning_evaluations (NEVER mutates BusinessState)"]
```

## 2. Gemini Provider (`app/agents/provider.py`)
- Uses the official `google-genai` Python SDK (`genai.Client` + `response_mime_type="application/json"` + `response_schema`).
- Configured via `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`, and `GEMINI_MAX_RETRIES`.
- Bounded exponential retries on transient `429`/`5xx`/network/timeout errors.
- Honest failure handling:
  - Missing/placeholder `GEMINI_API_KEY` → `503 ai_provider_unavailable` (never fabricates output).
  - Upstream rate limit → `429 ai_provider_rate_limited`.
  - Invalid/malformed JSON or schema mismatch → `502 ai_provider_invalid_response`.

## 3. Three Specialized Agents (`app/agents/`)
1. **Concept Connector (`concept_connector.py`)**: Grounds evaluation strictly in persisted `Scenario`, `Department`, `DepartmentRelationship`, `BusinessConcept`, and `ConceptRelationship` records; strips any hallucinated concept slugs not present in PostgreSQL.
2. **Socratic Business Mentor (`business_mentor.py`)**: Reads persisted `BusinessState`, recent `StudentDecision`s, `CampaignExecutionResult`s, and `CrisisEvent`s; separates `cited_actual_metrics` from `educational_assumptions`; provides hints and follow-up questions without mutating state.
3. **Learning Evaluator (`learning_evaluator.py`)**: Scores all **5 original blueprint criteria** (`0.00`–`20.00` each, summing to `0.00`–`100.00`):
   - `concept_accuracy` (0–20)
   - `connections` (0–20)
   - `tradeoff_awareness` (0–20)
   - `application` (0–20)
   - `explanation` (0–20)

   Deterministically maps to the **3 original learning-progress dimensions** (`0.00`–`100.00` each):
   - `concept_connections = (concept_accuracy + connections) / 40 * 100`
   - `decision_reasoning = (tradeoff_awareness + explanation) / 40 * 100`
   - `practical_application = (application / 20) * 100`

   **Evidence-Gated Mastery:** `< 40` (`novice`), `40–64.99` (`developing`), `65–84.99` (`proficient`), `>= 85` (`mastery` ONLY when `evidence_cited` is non-empty; otherwise capped at `proficient`).

## 4. Authenticated Endpoints (`/api/v1/ai`)
- `POST /api/v1/ai/sessions/{session_id}/concept-connect`
- `POST /api/v1/ai/sessions/{session_id}/mentor`
- `POST /api/v1/ai/sessions/{session_id}/evaluate`
- `GET /api/v1/ai/sessions/{session_id}/interactions`
- `GET /api/v1/ai/sessions/{session_id}/evaluations`
