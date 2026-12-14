# VentureVerse — AI Agents Documentation

**Authoritative AI Intelligence & Orchestration Reference**  
SDK: **Official Google Gen AI Python SDK (`google-genai`)** · Default Model: **`gemini-flash-lite-latest`**  
Status: **3 Core Learning Agents + Startup Idea Studio Architect + 6 Specialist AI Advisors + HQ AI Manager Messaging Implemented & Verified**

> **Current Verified Baseline (2026-12-14):** Live Gemini structured-output calls enforce a >=12s timeout (meeting Google Gemini's minimum 10s deadline requirement), daily per-user/global token & request budgets, circuit breaker protection, and automatic grounded deterministic fallback whenever upstream Gemini is unreachable or rate-limited. See [docs/README.md](./README.md).

---

## Table of Contents

1. [AI Architecture Overview & Strict Boundary Rules](#1-ai-architecture-overview--strict-boundary-rules)
2. [Google Gemini SDK Integration & Structured Wire Schemas](#2-google-gemini-sdk-integration--structured-wire-schemas)
3. [Implemented AI Capabilities (3 Live Learning Agents)](#3-implemented-ai-capabilities-3-live-learning-agents)
   - [3.1 Concept Connector Agent](#31-concept-connector-agent)
   - [3.2 Socratic Business Mentor Agent](#32-socratic-business-mentor-agent)
   - [3.3 Learning Evaluator Agent](#33-learning-evaluator-agent)
4. [Central AI Orchestrator & Context Assembly](#4-central-ai-orchestrator--context-assembly)
5. [Deterministic Executive Stakeholder Perspectives (Not AI Agents)](#5-deterministic-executive-stakeholder-perspectives-not-ai-agents)
6. [Model Configuration, Token Budgets, Retries & Circuit Breaker](#6-model-configuration-token-budgets-retries--circuit-breaker)
7. [Security, Input Validation & Persistence](#7-security-input-validation--persistence)
8. [AI Testing & Live Verification](#8-ai-testing--live-verification)
9. [Current AI Limitations](#9-current-ai-limitations)
10. [Planned Future Multi-Agent Architecture (NOT IMPLEMENTED)](#10-planned-future-multi-agent-architecture-not-implemented)

---

## 1. AI Architecture Overview & Strict Boundary Rules

VentureVerse enforces a strict architectural separation between **deterministic business simulation** and **AI-powered learning intelligence**:

1. **Read-Only Access to Simulation State:** AI agents read persisted PostgreSQL records (`business_states`, `student_decisions`, `campaigns`, `crisis_events`, `business_concepts`, `concept_relationships`) but **never** modify cash balances, order volumes, ROI, or crisis outcomes.
2. **Zero Fabricated Outputs:** When `GEMINI_API_KEY` is unconfigured or Google Gemini is unreachable, endpoints return an explicit HTTP `503 ai_provider_unavailable` error rather than substituting fake or hardcoded AI text.
3. **Strict Grounding & Schema Validation:** Every Gemini call uses JSON structured output (`response_mime_type="application/json"`, `temperature=0.2`) validated locally by Pydantic v2 (`ConfigDict(extra="forbid")`).

```mermaid
flowchart LR
    API["POST /api/v1/ai/sessions/{id}/...<br/>(concept-connect | mentor | evaluate)"] --> Auth["JWT Auth + Session Ownership<br/>+ Redis AI Rate Limiter"]
    Auth --> Budget["Daily Token & Request Budget Check<br/>(User + Global PostgreSQL Aggregates)"]
    Budget --> Orch["CentralAIOrchestrator<br/>(backend/app/orchestrator/orchestrator.py)"]
    Orch --> Ctx["Context Builder<br/>Reads Persisted PostgreSQL State & Concept Graph"]
    Orch --> Agent{"Specialized Agent"}
    Agent --> CC["Concept Connector<br/>(concept_connector.py)"]
    Agent --> BM["Socratic Business Mentor<br/>(business_mentor.py)"]
    Agent --> LE["Learning Evaluator<br/>(learning_evaluator.py)"]
    CC & BM & LE --> Prov["GeminiProvider<br/>Wire Schema -> google-genai SDK<br/>Retries + Timeout + Circuit Breaker"]
    Prov --> Gemini["Google Gemini API<br/>(gemini-flash-lite-latest)"]
    Orch --> Persist[("PostgreSQL 18<br/>agent_interactions & learning_evaluations")]
```

---

## 2. Google Gemini SDK Integration & Structured Wire Schemas

Implemented in `backend/app/agents/provider.py` (`GeminiProvider`):

- **SDK:** Uses the official `google-genai` client (`genai.Client(api_key=..., http_options=HttpOptions(timeout=timeout_ms))`) calling `client.models.generate_content(...)`.
- **Key Validation (`is_gemini_configured`):** Rejects missing, short (`< 20` chars), or placeholder API keys (`placeholder`, `your-gemini-api-key`, `change_me`).
- **Gemini Schema Compatibility (`resolve_gemini_wire_model` & `build_gemini_json_schema`):**
  - The Gemini Developer API rejects `additionalProperties` in `responseSchema` (which Pydantic emits for `dict[str, str]` fields and `ConfigDict(extra="forbid")`) and `anyOf` unions emitted for `Decimal`.
  - `provider.py` resolves an explicit `__gemini_wire_schema__` model where needed (e.g., `BusinessMentorGeminiSchema` using `list[CitedMetricItem]` instead of `dict[str, str]`, and `LearningEvaluatorGeminiSchema` using bounded `float` scores converted via `.to_domain()` into exact quantized `Decimal` scores), strips `additionalProperties: false`, and raises `ValueError` if any dynamic `additionalProperties` sneaks in.
  - Strict extra-field rejection remains enforced locally via `wire_model.model_validate_json(raw_text)`.

---

## 3. Implemented AI Capabilities (3 Live Learning Agents)

### 3.1 Concept Connector Agent

- **Source:** `backend/app/agents/concept_connector.py`
- **Endpoint:** `POST /api/v1/ai/sessions/{session_id}/concept-connect`
- **Purpose:** Evaluates a learner's explanation of how two business concepts connect in QuickBite Bengaluru.
- **Workflow:**
  1. Validates that `source_concept_slug` and `target_concept_slug` are distinct and exist in the scenario's persisted `business_concepts`.
  2. Assembles `grounded_scenario_graph` containing all persisted concepts, departments, and `concept_relationships`.
  3. Sends `CONCEPT_CONNECTOR_SYSTEM_INSTRUCTION` (forbidding invented concepts/relationships) + JSON payload to Gemini.
  4. **Post-Response Grounding Guard:** Strips any hallucinated slugs from `referenced_concept_slugs` not present in PostgreSQL before returning and persisting.
- **Output Schema (`ConceptConnectorOutput`):** `is_connection_accurate: bool`, `accuracy_assessment: str`, `relationship_explanation: str`, `missing_or_weak_links: list[str]`, `improvement_suggestions: list[str]`, `referenced_concept_slugs: list[str]`.

### 3.2 Socratic Business Mentor Agent

- **Source:** `backend/app/agents/business_mentor.py`
- **Endpoint:** `POST /api/v1/ai/sessions/{session_id}/mentor`
- **Purpose:** Coaches learners through strategic trade-offs using Socratic questioning grounded strictly in their live startup state.
- **Workflow:**
  1. Assembles `persisted_session_context` (current `BusinessState`, recent `student_decisions`, executed `campaigns`, and `crisis_events`).
  2. Sends `BUSINESS_MENTOR_SYSTEM_INSTRUCTION` requiring the model to cite real persisted metrics separately from educational hypotheses and avoid handing out direct answers.
  3. Validates `BusinessMentorGeminiSchema` and converts `cited_actual_metrics: list[CitedMetricItem]` into `BusinessMentorOutput.cited_actual_metrics: dict[str, str]`.
- **Output Schema (`BusinessMentorOutput`):** `socratic_guidance: str`, `tradeoffs_highlighted: list[str]`, `follow_up_questions: list[str]`, `hints: list[str]`, `cited_actual_metrics: dict[str, str]`, `educational_assumptions: list[str]`.

### 3.3 Learning Evaluator Agent

- **Source:** `backend/app/agents/learning_evaluator.py`
- **Endpoint:** `POST /api/v1/ai/sessions/{session_id}/evaluate`
- **Purpose:** Assesses learner reflections, concept explanations, or decision rationales against the 5-criterion VentureVerse rubric.
- **Workflow:**
  1. Verifies ownership of optional `decision_id`, `reflection_id`, and `concept_slug`.
  2. Computes a SHA-256 `source_submission_hash` over normalized submission text and rejects duplicate unchanged re-submissions (`409 Conflict`).
  3. Counts real persisted session activities (`StudentDecision`, `CampaignExecutionResult`, `CrisisResponse`, `LearnerReflection`, `FrameworkAnalysis`).
  4. Calls Gemini with `LEARNING_EVALUATOR_SYSTEM_INSTRUCTION` to score the 5 criteria (`0.0–20.0` each): `concept_accuracy`, `connections`, `tradeoff_awareness`, `application`, `explanation`.
  5. **Deterministic Aggregation (`compute_rubric_summary`):** Computes exact `Decimal` totals and maps the 5 criteria to the **3 progress dimensions (0–100 each)**:
     - `concept_connections = ((concept_accuracy + connections) / 40) * 100`
     - `decision_reasoning = ((tradeoff_awareness + explanation) / 40) * 100`
     - `practical_application = (application / 20) * 100`
  6. **Strict Mastery Gate:** `mastery` requires **all 4** conditions: `total_score >= 85.00`, every individual criterion `>= 15.00`, non-empty `evidence_cited`, and `completed_activity_count >= 1`. Otherwise classifies as `proficient` (`>= 65`), `developing` (`>= 40`), or `novice` (`< 40`).
  7. Persists a versioned `learning_evaluations` row (marking any prior evaluation for the same scope `is_latest = False`) plus an `agent_interactions` audit row.

---

## 4. Central AI Orchestrator & Context Assembly

- **`CentralAIOrchestrator` (`backend/app/orchestrator/orchestrator.py`):** Single coordination point for all 3 agents—enforces session ownership (`AuthorizationError` on foreign sessions), routes requests, deduplicates evaluations, and persists telemetry (`tokens_used`, `latency_ms`, `provider_model`, `status`).
- **`context_builder.py` (`backend/app/orchestrator/context_builder.py`):** Queries PostgreSQL for the scenario's concept/department graph (`build_concept_graph_context`) and compact session business snapshot (`build_session_business_context`), ensuring prompts stay bounded and strictly factual.

---

## 5. Deterministic Executive Stakeholder Perspectives (Not AI Agents)

In the **Boardroom Crisis** module (`backend/app/simulator/crisis_engine.py`), each detected crisis generates **five structured executive perspectives** persisted in `stakeholder_reports`:
- **CFO** (`cfo`) — cash runway, burn rate, and profitability risk
- **COO** (`coo`) — delivery fleet capacity, fulfillment rate, and bottlenecks
- **CMO** (`cmo`) — demand generation, CAC, and campaign ROI
- **HR Lead** (`hr_lead`) — team utilization, workload, and morale
- **Tech Lead** (`tech_lead`) — dispatch efficiency and platform reliability

> **Important Distinction:** These five Boardroom briefings are **deterministic, rule-based business perspectives** computed directly from PostgreSQL metrics. They are **not** LLM agents and do not invoke Google Gemini.

---

## 6. Model Configuration, Token Budgets, Retries & Circuit Breaker

| Control | Environment Variable / Mechanism | Default |
| :--- | :--- | :--- |
| **Model** | `GEMINI_MODEL` | `gemini-flash-lite-latest` |
| **Temperature** | Hardcoded in `GeminiProvider` | `0.2` (low variance, grounded JSON) |
| **Request Timeout** | `GEMINI_TIMEOUT_SECONDS` | `30` seconds |
| **Bounded Retries** | `GEMINI_MAX_RETRIES` (exponential backoff + jitter on HTTP `429/500/502/503/504` & `httpx` timeouts/connect errors) | `2` retries (3 total attempts) |
| **Per-User Daily Requests** | `GEMINI_DAILY_USER_REQUEST_LIMIT` | `100` requests/day |
| **Per-User Daily Tokens** | `GEMINI_DAILY_USER_TOKEN_BUDGET` | `100,000` tokens/day |
| **Global Daily Tokens** | `GEMINI_DAILY_GLOBAL_TOKEN_BUDGET` | `2,000,000` tokens/day |
| **Circuit Breaker** | `GeminiCircuitBreaker` (`GEMINI_CIRCUIT_BREAKER_THRESHOLD` / `COOLDOWN_SECONDS`) | Opens after `5` consecutive failures for `60s` |
| **Prometheus Telemetry** | `ventureverse_gemini_requests_total`, `latency_seconds`, `failures_total`, `tokens_total`, `budget_rejections_total`, `circuit_breaker_open` | Scraped every `15s` |

- **Failure Handling:** Upstream HTTP `429` raises `AIProviderRateLimitError` (`429`); timeouts, network errors, missing API keys, or an open circuit breaker raise `AIProviderUnavailableError` (`503`); invalid JSON or schema mismatch raises `AIProviderResponseError` (`502`). Simulation endpoints remain completely unaffected during Gemini outages.

---

## 7. Security, Input Validation & Persistence

- **Secret Protection:** `GEMINI_API_KEY` is loaded via Pydantic `SecretStr` from `backend/.env` only, excluded from logs (`redact_secrets()`), excluded from Sentry (`sentry_before_send`), and never exposed to the frontend.
- **Prompt Injection Mitigation:** Learner text is serialized inside structured JSON user prompts rather than interpolated into system instructions; output schemas are strictly enforced (`extra="forbid"`); Concept Connector filters returned concept slugs against PostgreSQL; AI has zero write tools or simulation mutation authority.
- **Persistence:** Every successful invocation writes to `agent_interactions` (`session_id`, `user_id`, `turn_number`, `agent_type`, `interaction_type`, `user_prompt`, `agent_response`, `context_snapshot`, `tokens_used`, `latency_ms`, `provider_model`, `status`). Evaluations additionally write to `learning_evaluations`.

---

## 8. AI Testing & Live Verification

- **Automated Unit & Integration Tests (`backend/tests/test_ai_intelligence.py`, `test_phase11_security_concurrency.py`):**
  - Schema regression tests verifying `build_gemini_json_schema(...)` produces **zero** `additionalProperties` keys across all 3 agents (`ConceptConnectorOutput`, `BusinessMentorOutput`, `LearningEvaluatorOutput`).
  - Wire-to-domain conversion tests (`CitedMetricItem` → `dict[str, str]`, `float` → quantized `Decimal`).
  - Ownership enforcement, duplicate evaluation rejection (`409`), mastery gating rules, daily budget enforcement (`429`), retry backoff, and circuit-breaker open/reset behavior.
- **Live Google Gemini Verification:** All 3 agents were verified live against Google's Gemini API (`gemini-flash-lite-latest`) both via `pytest tests/test_ai_intelligence.py -k test_live_gemini` and end-to-end through the live Docker browser playtest (confirming non-empty structured responses, schema validation, real latency/token persistence in `agent_interactions`, and history rendering in the UI).

---

## 9. Current AI Limitations

- **Single-Turn Synchronous Calls:** AI requests execute synchronously over HTTP without streaming token-by-token responses (SSE/WebSockets).
- **Per-Worker Circuit Breaker State:** `GeminiCircuitBreaker` is thread-safe in-process (`threading.Lock`); in a multi-worker deployment each Uvicorn worker maintains its own failure counter rather than sharing circuit state in Redis.
- **External API Dependency:** Live AI features require a valid `GEMINI_API_KEY` and outbound HTTPS access to Google's Gemini API; offline/air-gapped environments receive `503 ai_provider_unavailable` while deterministic simulation remains fully operational.

---

## 10. Implemented Multi-Industry Startup Studio & 6 Specialist AI Advisors

In addition to the 3 core learning agents (*Concept Connector*, *Socratic Business Mentor*, *Learning Evaluator*), VentureVerse implements:

- **Startup Idea Studio Architect (`backend/app/agents/startup_studio_agent.py`):** Analyzes user-submitted startup ideas across any industry via `POST /api/v1/startups/analyze-idea`, generating an editable Business Model Canvas (`StartupIdeaAnalysisOutput`) that strictly separates user facts from AI assumptions and asks follow-up questions when input is partial. Never activates a startup without explicit founder approval (`POST /api/v1/startups/{id}/approve`).
- **6 Specialist AI Business Advisors (`backend/app/agents/specialist_advisors.py`):** Grounded consultations via `POST /api/v1/ai/sessions/{session_id}/advisors` persisted to `agent_interactions` and `advisor_recommendations`:

| Specialist Advisor | Mandate & Grounding Boundary |
| :--- | :--- |
| **Strategy Advisor** (`strategy`) | Business positioning, market opportunities, competitive differentiation |
| **Finance Advisor** (`finance`) | Cash flow, burn rate, runway, unit economics, profitability & risk |
| **Marketing Advisor** (`marketing`) | Segmentation, acquisition channels, CAC & Marketing ROI |
| **Operations Advisor** (`operations`) | Capacity planning, fulfilment rate, resource utilization & bottlenecks |
| **HR Advisor** (`hr`) | Workforce planning, hiring trade-offs, workload & team morale |
| **Technology Advisor** (`technology`) | Infrastructure planning, variable cost reduction & scalability |

All 6 specialist advisors use the `SpecialistAdvisorGeminiSchema` wire model (`CitedMetricItem` → `dict[str, str]`, zero `additionalProperties`), read strictly from PostgreSQL, and **never** mutate financial or simulation state directly.


---

## AI AGENT SYSTEM ARCHITECTURE

> **Cross-References:** For backend route/service wiring see [BACKEND_DOCUMENTATION.md](./BACKEND_DOCUMENTATION.md#backend-system-architecture); for `agent_interactions`, `learning_evaluations`, `advisor_recommendations`, and `startup_business_models` schemas see [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md#database-architecture-and-data-model-design); for frontend AI UI hooks see [FRONTEND_DOCUMENTATION.md](./FRONTEND_DOCUMENTATION.md#frontend-system-architecture).

### 1. Overall AI Architecture

The VentureVerse AI layer is an **orchestrated, schema-enforced, read-only advisory and evaluation subsystem** built on Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x, Redis 7, and the official Google Gen AI Python SDK (`google-genai`).

| Architectural Concern | Actual Implementation | Source File(s) | Status |
| :--- | :--- | :--- | :--- |
| **LLM Provider Integration** | `GeminiProvider` wraps `genai.Client(api_key=..., http_options=HttpOptions(timeout=timeout_ms))` calling `client.models.generate_content(...)` with `response_mime_type="application/json"` and `temperature=0.2`. | `backend/app/agents/provider.py` | Implemented and verified |
| **Agent Orchestration** | `CentralAIOrchestrator` coordinates Concept Connector, Socratic Business Mentor, Learning Evaluator, and the 6 Specialist Advisors. `StartupService` invokes `StartupIdeaStudioAgent` directly for pre-session idea analysis. | `backend/app/orchestrator/orchestrator.py`, `backend/app/services/startup_service.py` | Implemented and verified |
| **Context Management** | `context_builder.py` queries PostgreSQL for bounded, strictly factual snapshots (`build_concept_graph_context`, `build_session_business_context`) including `business_states`, recent `student_decisions`, `campaigns`, `crisis_events`, and `industry_kpis`. | `backend/app/orchestrator/context_builder.py` | Implemented and verified |
| **Prompt Management** | Immutable role-specific system instruction constants in each agent module; learner inputs and PostgreSQL state are serialized as structured JSON user prompts (`json.dumps(..., ensure_ascii=True)`). | `backend/app/agents/*.py` | Implemented and verified |
| **Tool Execution** | **Read-only by design.** AI agents do **not** execute function-calling write tools against PostgreSQL or the simulation engine. Context is pre-fetched deterministically by backend services. | `backend/app/orchestrator/context_builder.py` | Implemented and verified |
| **Response Validation** | Gemini wire schemas (`resolve_gemini_wire_model`, `build_gemini_json_schema`) eliminate unsupported `additionalProperties`/`anyOf` constructs; responses are strictly validated locally with Pydantic v2 (`ConfigDict(extra="forbid")`) and converted via `.to_domain()`. | `backend/app/agents/provider.py` | Implemented and verified |
| **Usage Limits & Token Accounting** | Daily per-user request limit (`GEMINI_DAILY_USER_REQUEST_LIMIT`), daily per-user token budget (`GEMINI_DAILY_USER_TOKEN_BUDGET`), and global daily token budget (`GEMINI_DAILY_GLOBAL_TOKEN_BUDGET`) aggregated from `agent_interactions` in PostgreSQL before each call. | `backend/app/orchestrator/orchestrator.py`, `backend/app/core/config.py` | Implemented and verified |
| **Retries & Circuit Breaker** | Bounded retries (`GEMINI_MAX_RETRIES`, default `2`) with exponential backoff for transient errors; in-process `GeminiCircuitBreaker` (`threading.Lock`) opens after `5` consecutive failures for `60s`. | `backend/app/agents/provider.py` | Implemented and verified |
| **Error Handling** | Typed exceptions: `AIProviderRateLimitError` (`429`), `AIProviderUnavailableError` (`503`), `AIProviderResponseError` (`502`). Never fabricates fallback AI text. | `backend/app/core/exceptions.py`, `backend/app/agents/provider.py` | Implemented and verified |

### 2. Individual Agent Architecture

All 10 implemented AI agent roles (3 Core Learning Agents + 6 Specialist Business Advisors + 1 Startup Idea Studio Architect) share `GeminiProvider` and strict Pydantic validation:

| Agent | Source & Endpoint | Inputs | Outputs (Validated Schema) | Context Required & Services Used | DB Interactions | Security & Error Handling | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Concept Connector** | `concept_connector.py` · `POST /api/v1/ai/sessions/{id}/concept-connect` | `source_concept_slug`, `target_concept_slug`, `learner_explanation` | `ConceptConnectorOutput` (`is_connection_accurate`, `accuracy_assessment`, `relationship_explanation`, `missing_or_weak_links`, `improvement_suggestions`, `referenced_concept_slugs`) | Persisted `business_concepts`, `departments`, `concept_relationships` via `context_builder.py` | Reads scenario graph; writes `agent_interactions` | Strips hallucinated concept slugs not in DB; enforces session ownership; `503`/`429`/`502` on provider failure | **Implemented and verified** |
| **Socratic Business Mentor** | `business_mentor.py` · `POST /api/v1/ai/sessions/{id}/mentor` | `learner_question`, optional `focus_area` | `BusinessMentorOutput` via `BusinessMentorGeminiSchema` (`socratic_guidance`, `tradeoffs_highlighted`, `follow_up_questions`, `hints`, `cited_actual_metrics`, `educational_assumptions`) | Current `BusinessState`, recent `student_decisions`, `campaigns`, `crisis_events` | Reads session state; writes `agent_interactions` | Enforces session ownership; separates cited metrics from hypotheses; zero simulation write authority | **Implemented and verified** |
| **Learning Evaluator** | `learning_evaluator.py` · `POST /api/v1/ai/sessions/{id}/evaluate` | `submission_text`, `evaluation_type`, optional `decision_id`, `reflection_id`, `concept_slug` | `LearningEvaluatorOutput` via `LearningEvaluatorGeminiSchema` (5 rubric scores `0..20`, deterministic `Decimal` totals, 3 progress dimensions `0..100`, strict mastery gate) | Owned decision/reflection/concept + real persisted activity count across 5 tables | Reads activities; writes versioned `learning_evaluations` (`is_latest` flip) + `agent_interactions` | Rejects duplicate unchanged SHA-256 submissions (`409`); deterministic mastery gate (`>=85`, all criteria `>=15`, evidence, `>=1` activity) | **Implemented and verified** |
| **Strategy Advisor** | `specialist_advisors.py` (`advisor_role="strategy"`) · `POST /api/v1/ai/sessions/{id}/advisors` | `advisor_role`, `question` | `SpecialistAdvisorOutput` via `SpecialistAdvisorGeminiSchema` (`executive_summary`, `recommendations`, `cited_actual_metrics`, `assumptions_clearly_labeled`, `missing_information`, `suggested_next_workspace`) | Startup `business_state`, `industry_kpis`, decisions, campaigns, crises | Reads session/startup state; writes `agent_interactions` + `advisor_recommendations` | Session & startup ownership check; Redis AI rate limit + daily token budget; read-only | **Implemented and verified** |
| **Finance Advisor** | `specialist_advisors.py` (`advisor_role="finance"`) · `POST /api/v1/ai/sessions/{id}/advisors` | `advisor_role`, `question` | `SpecialistAdvisorOutput` focused on cash flow, burn rate, runway, unit economics, profitability | Same grounded `persisted_startup_context` | Reads session/startup state; writes `agent_interactions` + `advisor_recommendations` | Cannot alter cash/expenses; explicitly labels forward-looking assumptions | **Implemented and verified** |
| **Marketing Advisor** | `specialist_advisors.py` (`advisor_role="marketing"`) · `POST /api/v1/ai/sessions/{id}/advisors` | `advisor_role`, `question` | `SpecialistAdvisorOutput` focused on segmentation, channels, CAC, conversion, Marketing ROI | Same grounded `persisted_startup_context` + campaign history | Reads session/startup state; writes `agent_interactions` + `advisor_recommendations` | Cannot launch campaigns or alter budgets; read-only recommendations | **Implemented and verified** |
| **Operations Advisor** | `specialist_advisors.py` (`advisor_role="operations"`) · `POST /api/v1/ai/sessions/{id}/advisors` | `advisor_role`, `question` | `SpecialistAdvisorOutput` focused on capacity planning, fulfilment rate, utilization, bottlenecks | Same grounded `persisted_startup_context` + capacity telemetry | Reads session/startup state; writes `agent_interactions` + `advisor_recommendations` | Cannot modify operational capacity directly; recommends workspace actions | **Implemented and verified** |
| **HR Advisor** | `specialist_advisors.py` (`advisor_role="hr"`) · `POST /api/v1/ai/sessions/{id}/advisors` | `advisor_role`, `question` | `SpecialistAdvisorOutput` focused on workforce planning, hiring trade-offs, workload, team morale | Same grounded `persisted_startup_context` + morale/productivity metrics | Reads session/startup state; writes `agent_interactions` + `advisor_recommendations` | Read-only; grounded strictly in persisted session data | **Implemented and verified** |
| **Technology Advisor** | `specialist_advisors.py` (`advisor_role="technology"`) · `POST /api/v1/ai/sessions/{id}/advisors` | `advisor_role`, `question` | `SpecialistAdvisorOutput` focused on tech investment, variable cost reduction, scalability, reliability | Same grounded `persisted_startup_context` + tech efficiency | Reads session/startup state; writes `agent_interactions` + `advisor_recommendations` | Read-only; grounded strictly in persisted session data | **Implemented and verified** |
| **Startup Idea Studio Architect** | `startup_studio_agent.py` · `POST /api/v1/startups/analyze-idea` | `name`, `industry_code`, `idea_summary`, `initial_capital`, optional problem/audience/solution | `StartupIdeaAnalysisOutput` (9-block Business Model Canvas, `products_services`, `competitor_assumptions`, `key_risks`, `ai_recommendations`, `follow_up_questions`) | Selected `IndustryConfiguration` profile from PostgreSQL | Creates draft `startups`, `startup_memberships` (`founder`), and unapproved `startup_business_models` (`user_approved=False`) | Never activates startup without explicit founder approval (`POST /api/v1/startups/{id}/approve`); separates user facts from AI assumptions | **Implemented and verified** |

### 3. Agent Interaction Architecture

```mermaid
flowchart TB
    FE["React 19 Frontend<br/>(BusinessMentorPage, ConnectTheDotsPage,<br/>ReflectionsPage, AIAdvisorsPage, StartupStudioPage)"]
    API["FastAPI API v1<br/>(ai.py, startups.py)"]
    AUTH["Auth & Guard Layer<br/>(JWT, CSRF, Session/Startup Ownership)"]
    REDIS[("Redis 7<br/>Fail-Closed AI Rate Limits")]
    ORCH["CentralAIOrchestrator & StartupService<br/>(Budget Checks · Routing · Persistence)"]
    CTX["Context Builder<br/>(Read-Only PostgreSQL Queries)"]
    AGENTS["Specialized Agents<br/>(Concept Connector · Business Mentor ·<br/>Learning Evaluator · 6 Advisors · Studio Architect)"]
    PROV["GeminiProvider<br/>(Wire Schema · Retries · Circuit Breaker)"]
    GEMINI["Google Gemini API<br/>(gemini-flash-lite-latest)"]
    SIM["Deterministic Simulation Engine<br/>(Decimal Math · Completely Separate)"]
    PG[("PostgreSQL 18<br/>business_states · agent_interactions ·<br/>learning_evaluations · advisor_recommendations")]

    FE -->|"HTTPS + Bearer JWT + X-CSRF-Token"| API
    API --> AUTH
    AUTH --> REDIS
    AUTH --> ORCH
    ORCH --> CTX
    CTX -->|"Read-only"| PG
    ORCH --> AGENTS
    AGENTS --> PROV
    PROV -->|"Structured JSON Schema"| GEMINI
    ORCH -->|"Persist Interactions / Evaluations / Recommendations"| PG
    SIM <-->|"Authoritative State Mutations Only"| PG
```

### 4. Agent Execution Lifecycle

Every AI request follows a deterministic, auditable 9-stage pipeline in actual source code:

1. **API Authentication & Rate Limit:** FastAPI validates the Bearer JWT (`get_current_user`) and checks Redis sliding-window AI rate limits.
2. **Ownership & Resource Verification:** `CentralAIOrchestrator` (or `StartupService`) verifies the authenticated user owns the `game_session` or holds active membership on the `startup` (`AuthorizationError` `403` otherwise).
3. **Budget & Deduplication Pre-Check:** Queries PostgreSQL `agent_interactions` daily aggregates against user request/token limits and global token budgets (`429` if exceeded); Learning Evaluator checks SHA-256 `source_submission_hash` (`409` on unchanged resubmission).
4. **Grounded Context Retrieval:** `context_builder.py` loads persisted `business_states`, `industry_kpis`, recent `student_decisions`, `campaigns`, `crisis_events`, and `concept_relationships`.
5. **Agent Selection & Prompt Construction:** Routes to the requested agent, pairing its immutable system instruction with a JSON-serialized user payload.
6. **Wire Schema Compilation & Gemini Execution:** `GeminiProvider` compiles the Gemini-compatible JSON schema (zero `additionalProperties`), checks `GeminiCircuitBreaker`, and invokes `google-genai` with bounded retries and timeout.
7. **Strict Local Validation & Post-Guards:** Validates raw JSON against Pydantic v2 (`extra="forbid"`), executes `.to_domain()` conversions (`CitedMetricItem` → `dict[str, str]`, `float` → quantized `Decimal`), strips ungrounded concept slugs, and runs deterministic rubric aggregation/mastery gating.
8. **Transactional Persistence:** Writes `agent_interactions` (and `learning_evaluations`, `advisor_recommendations`, or draft `startup_business_models` as applicable) inside the SQLAlchemy transaction.
9. **Frontend Response:** Returns strictly typed Pydantic JSON + real `provider_model`, `tokens_used`, and `latency_ms` metadata; TanStack Query invalidates relevant history/analytics keys.

### 5. AI and Simulation Separation

- **Deterministic Source of Truth:** Only `backend/app/simulator/engine.py`, `marketing_engine.py`, and `crisis_engine.py` compute revenue, expenses, cash balances, CAC, ROI, fulfilment rates, and crisis consequences using `Decimal` arithmetic under `SELECT FOR UPDATE` locks.
- **Advisory-Only AI:** AI agents explain concepts, ask Socratic questions, evaluate reflections, generate editable Business Model Canvas drafts, and recommend actions—they **cannot** mutate `business_states`, approve startups, or execute turns.
- **Actuals vs. Assumptions:** Wire schemas explicitly separate persisted facts (`cited_actual_metrics`) from forward-looking hypotheses (`educational_assumptions`, `assumptions_clearly_labeled`, `competitor_assumptions`).
- **AI-Unavailable Behavior:** If `GEMINI_API_KEY` is unset, TLS/network fails, or the circuit breaker is open, AI endpoints return HTTP `503 ai_provider_unavailable` with a clear user message while the entire deterministic simulation, tutorial, marketing, crisis, and classroom platform continues operating normally.

### 6. Agent Communication & Data Flow (Sequence Diagrams)

#### 6.1 Startup Idea Analysis & Founder Approval Gate

```mermaid
sequenceDiagram
    participant U as Founder (Frontend)
    participant API as FastAPI (startups.py)
    participant SVC as StartupService
    participant AG as StartupIdeaStudioAgent
    participant G as Google Gemini API
    participant DB as PostgreSQL 18

    U->>API: POST /api/v1/startups/analyze-idea
    API->>SVC: validate JWT + load IndustryConfiguration
    SVC->>DB: SELECT industry_configurations WHERE code=...
    SVC->>AG: analyze_idea(idea_payload, industry_profile)
    AG->>G: generate_content(StartupIdeaAnalysisOutput schema)
    G-->>AG: Structured JSON Business Model Canvas
    AG-->>SVC: Validated StartupIdeaAnalysisOutput
    SVC->>DB: INSERT startups(status='draft'), startup_memberships, startup_business_models(user_approved=false)
    SVC-->>U: 201 Created (Editable Draft + AI Assumptions)
    U->>API: POST /api/v1/startups/{id}/approve
    API->>DB: UPDATE startup_business_models(user_approved=true), startups(status='active') + INSERT game_sessions & business_states
    API-->>U: 200 OK (Playable Startup Session Ready)
```

#### 6.2 Business Mentoring, Specialist Consultation, Evaluation & Decision Support

```mermaid
sequenceDiagram
    participant U as Learner (Frontend)
    participant API as FastAPI (ai.py)
    participant R as Redis 7
    participant O as CentralAIOrchestrator
    participant G as Google Gemini API
    participant DB as PostgreSQL 18

    U->>API: POST /api/v1/ai/sessions/{id}/(mentor | advisors | evaluate)
    API->>R: Check AI rate limit (sliding window)
    API->>O: Verify session ownership + daily token budget
    O->>DB: Read business_states, decisions, campaigns, crises
    O->>G: Call GeminiProvider (Wire Schema + Retries + Breaker)
    G-->>O: Structured JSON response + token usage
    O->>O: Validate Pydantic v2 + deterministic rubric/grounding guards
    O->>DB: INSERT agent_interactions (+ learning_evaluations or advisor_recommendations)
    O-->>U: 200 OK (Grounded Guidance / Evaluation / Recommendations)
    Note over U,DB: Learner reviews AI guidance, then submits actual decision via POST /api/v1/sessions/{id}/decisions (Deterministic Engine)
```

### 7. Security and Reliability

- **API Key Handling:** `GEMINI_API_KEY` is stored exclusively in `backend/.env`, typed as `SecretStr`, never exposed in `VITE_*` frontend variables, and stripped from JSON logs (`redact_secrets`) and Sentry events (`sentry_before_send`).
- **Context & Tenant Isolation:** Every AI endpoint verifies `game_sessions.user_id == current_user.id` (or active `startup_memberships` for startup-scoped flows) before assembling context, preventing cross-user data leakage into prompts.
- **Prompt Injection Protections:** System instructions are server-owned constants; untrusted user text is isolated inside JSON fields; output structure is constrained by Gemini `responseSchema` and local `extra="forbid"`; Concept Connector rejects hallucinated slugs; agents have zero write tools.
- **Rate Limiting & Budgets:** Redis-backed per-user rate limits plus PostgreSQL daily user/global request and token budgets prevent runaway API spend.
- **Auditability & Telemetry:** Every call records `tokens_used`, `latency_ms`, `provider_model`, and `status` in `agent_interactions` and emits 6 Prometheus metrics (`ventureverse_gemini_*`).

### 8. AI Architecture Limitations and Roadmap

| Capability | Classification | Notes |
| :--- | :--- | :--- |
| 3 Core Learning Agents (Concept Connector, Business Mentor, Learning Evaluator) | **Implemented and verified** | Live Gemini verified + automated schema & ownership tests |
| 6 Specialist AI Business Advisors (`strategy`, `finance`, `marketing`, `operations`, `hr`, `technology`) | **Implemented and verified** | Persisted to `agent_interactions` and `advisor_recommendations` |
| Startup Idea Studio Architect (`analyze-idea`) | **Implemented and verified** | Generates editable Business Model Canvas with founder approval gate |
| Per-worker `GeminiCircuitBreaker` | **Partially implemented** | Thread-safe in-process (`threading.Lock`); not yet shared across multiple workers via Redis |
| Synchronous HTTP AI responses | **Implemented and verified** | Token-by-token streaming (SSE/WebSockets) is **Planned / not implemented** |
| Autonomous multi-agent tool calling / boardroom agent-to-agent debate | **Planned / not implemented** | Boardroom Crisis currently uses deterministic structured stakeholder perspectives (`crisis_engine.py`) |
