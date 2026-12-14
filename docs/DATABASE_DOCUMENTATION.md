# VentureVerse — Database Documentation

**Authoritative PostgreSQL & Schema Technical Reference**  
Engine: **PostgreSQL 18 (`postgresql+psycopg://`) · SQLAlchemy 2.x · Alembic (`20261214_0015 (head)`)**  
Schema Scope: **50 Normalized Application Tables** (+ `alembic_version` = **51 tables total**) · **15 Linear Alembic Migrations (`0001`–`0015`)** · **Zero `Float` Columns** (exact `NUMERIC` for all financial & scoring data)

> **Recent Schema Additions (`0013`–`0015`):**
> - `20261214_0013_game_progression_and_world.py` — Player progression, XP/level state, unlocked districts, achievements, and Startup Rush run history (`game_profiles`, `game_runs`).
> - `20261214_0014_company_life_workplace.py` — 3D HQ company employees, inbox messaging threads, natural-language business decision proposals, and workplace assignments.
> - `20261214_0015_founder_journey_delegation_boardroom_crisis.py` — 15-stage Founder Journey state, project budgets, employee task delegation, boardroom sessions, and multi-department crisis records. See [docs/README.md](./README.md).

---

## Table of Contents

1. [PostgreSQL Architecture & Design Principles](#1-postgresql-architecture--design-principles)
2. [Entity Relationship Diagram (ERD)](#2-entity-relationship-diagram-erd)
3. [Complete Table Reference (All 34 Application Tables)](#3-complete-table-reference-all-34-application-tables)
4. [Data Ownership, Isolation & Classroom Relationships](#4-data-ownership-isolation--classroom-relationships)
5. [Simulation, Financial & AI Persistence Architecture](#5-simulation-financial--ai-persistence-architecture)
6. [Alembic Migration History (11 Linear Revisions)](#6-alembic-migration-history-11-linear-revisions)
7. [Transaction Management & Concurrency Controls](#7-transaction-management--concurrency-controls)
8. [Database Initialization & Seed Data](#8-database-initialization--seed-data)
9. [Backup, Restore & Disaster Recovery](#9-backup-restore--disaster-recovery)
10. [Data Retention, Integrity & Limitations](#10-data-retention-integrity--limitations)

---

## 1. PostgreSQL Architecture & Design Principles

- **Primary Database:** PostgreSQL 18 (`ventureverse` for development/production; `ventureverse_test` for isolated automated pytest runs).
- **Primary Keys & Timestamps:** Every application table inherits `UUIDMixin` (`id: CHAR(32)` storing canonical hex UUIDs) and `TimestampMixin` (`created_at`, `updated_at` UTC timestamps).
- **Exact Financial Precision:** Every monetary balance, budget, cost, CAC, ROI, percentage, and rubric score uses PostgreSQL `NUMERIC(p, s)` mapped to Python `Decimal`. Zero `FLOAT` or `DOUBLE PRECISION` columns exist anywhere in the schema.
- **Database-Enforced Integrity:** Every enum-like status, role, score range (`0..100`), non-negative counter, and self-loop prevention rule is enforced directly via PostgreSQL `CHECK` and `UNIQUE` constraints—not solely in application code.
- **Connection Pooling:** SQLAlchemy 2.x pool configured via `DB_POOL_SIZE` and `DB_MAX_OVERFLOW` with `pool_pre_ping=True`, instrumented live by Prometheus gauges (`ventureverse_db_pool_checked_out`, `ventureverse_db_pool_size`, `ventureverse_db_pool_overflow`).

---

## 2. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    users ||--|| learner_profiles : "has profile"
    users ||--o{ auth_sessions : "owns refresh sessions"
    users ||--o{ game_sessions : "plays"
    users ||--o{ classrooms : "teaches (educator)"
    users ||--o{ classroom_memberships : "joins (student)"
    users ||--o{ assignment_submissions : "submits"
    users ||--o{ admin_audit_logs : "acts as admin"

    scenarios ||--o{ departments : "defines"
    scenarios ||--o{ business_concepts : "contains"
    scenarios ||--o{ missions : "sequences"
    scenarios ||--o{ game_sessions : "instantiates"
    scenarios ||--o{ classrooms : "assigned to"

    departments ||--o{ department_relationships : "links"
    departments ||--o{ business_concepts : "owns"
    business_concepts ||--o{ concept_relationships : "connects"

    game_sessions ||--|| business_states : "tracks current state"
    game_sessions ||--o{ business_metric_snapshots : "records turns"
    game_sessions ||--o{ student_decisions : "logs decisions"
    game_sessions ||--o{ campaigns : "runs marketing"
    game_sessions ||--o{ campaign_execution_results : "records ROI"
    game_sessions ||--o{ crisis_events : "triggers crises"
    game_sessions ||--o{ agent_interactions : "logs AI turns"
    game_sessions ||--o{ learner_reflections : "captures reflections"
    game_sessions ||--o{ learning_evaluations : "grades mastery"
    game_sessions ||--o{ session_mission_progress : "tracks missions"
    game_sessions ||--o{ framework_analyses : "stores frameworks"
    game_sessions ||--o| session_results : "summarizes"

    marketing_audiences ||--o{ campaigns : "targets"
    campaigns ||--o{ campaign_allocations : "splits budget"
    campaigns ||--o| campaign_execution_results : "produces"

    crisis_events ||--o| boardroom_reports : "generates"
    crisis_events ||--o{ stakeholder_reports : "5 perspectives"
    crisis_events ||--o{ crisis_response_options : "offers strategies"
    crisis_events ||--o{ crisis_responses : "resolves via"

    classrooms ||--o{ classroom_memberships : "enrolls"
    classrooms ||--o{ classroom_assignments : "publishes"
    classroom_assignments ||--o{ assignment_submissions : "collects"
```

---

## 3. Complete Table Reference (All 34 Application Tables)

Legend: `!` = `NOT NULL`, `?` = nullable. Every table includes `id: CHAR(32) PK!`, `created_at: DATETIME!`, `updated_at: DATETIME!`.

### 3.1 Identity, Authentication & Learner Profiles (3 Tables)

| Table | Key Columns & Types | Foreign Keys | Unique / Check Constraints & Indexes |
| :--- | :--- | :--- | :--- |
| **`users`** | `email: VARCHAR(255)!`, `password_hash: VARCHAR(255)!`, `full_name: VARCHAR(150)!`, `role: VARCHAR(30)!`, `is_active: BOOLEAN!`, `is_verified: BOOLEAN!`, `last_login_at: DATETIME?` | — | **CK:** `role IN ('learner', 'educator', 'admin')` · **IDX:** `ix_users_email` (unique) |
| **`learner_profiles`** | `user_id: CHAR(32)!`, `institution: VARCHAR(200)?`, `academic_level: VARCHAR(50)?`, `experience_level: VARCHAR(30)!`, `learning_goals: TEXT?`, `preferred_language: VARCHAR(20)!`, `total_sessions_completed: INTEGER!`, `highest_score: NUMERIC(5,2)?`, `metadata_json: JSON!` | `user_id → users.id` | **CK:** `experience_level IN ('beginner', 'intermediate', 'advanced')`, `total_sessions_completed >= 0`, `highest_score BETWEEN 0 AND 100` · **IDX:** `ix_learner_profiles_user_id` (unique) |
| **`auth_sessions`** | `user_id: CHAR(32)!`, `token_family_id: CHAR(32)!`, `refresh_token_hash: VARCHAR(64)!`, `expires_at: DATETIME!`, `revoked_at: DATETIME?`, `replaced_by_session_id: CHAR(32)?`, `user_agent: VARCHAR(300)?`, `ip_address: VARCHAR(64)?` | `user_id → users.id`, `replaced_by_session_id → auth_sessions.id` | **CK:** `length(refresh_token_hash) = 64` · **IDX:** `ix_auth_sessions_family_id`, `ix_auth_sessions_refresh_token_hash`, `ix_auth_sessions_user_id`, `ix_auth_sessions_user_revoked` |

### 3.2 Scenarios, Departments, Concept Graph & Missions (6 Tables)

| Table | Key Columns & Types | Foreign Keys | Unique / Check Constraints & Indexes |
| :--- | :--- | :--- | :--- |
| **`scenarios`** | `slug: VARCHAR(100)!`, `title: VARCHAR(200)!`, `subtitle: VARCHAR(300)?`, `description: TEXT!`, `industry: VARCHAR(100)!`, `city: VARCHAR(100)!`, `currency_code: VARCHAR(3)!`, `initial_capital: NUMERIC(14,2)!`, `total_turns: INTEGER!`, `difficulty_level: VARCHAR(30)!`, `is_active: BOOLEAN!`, `initial_state_config: JSON!` | — | **CK:** `difficulty_level IN ('beginner', 'standard', 'advanced')`, `total_turns > 0`, `initial_capital > 0` · **IDX:** `ix_scenarios_slug` (unique), `ix_scenarios_is_active` |
| **`departments`** | `scenario_id: CHAR(32)!`, `slug: VARCHAR(60)!`, `name: VARCHAR(100)!`, `description: TEXT!`, `responsibilities: JSON!`, `kpis_owned: JSON!`, `display_order: INTEGER!` | `scenario_id → scenarios.id` | **UQ:** `(scenario_id, slug)` · **CK:** `display_order >= 1` · **IDX:** `ix_departments_scenario_id` |
| **`department_relationships`** | `source_department_id: CHAR(32)!`, `target_department_id: CHAR(32)!`, `relationship_type: VARCHAR(50)!`, `description: TEXT!` | `source_department_id → departments.id`, `target_department_id → departments.id` | **UQ:** `(relationship_type, source_department_id, target_department_id)` · **CK:** `source <> target`, `relationship_type IN ('depends_on', 'funds', 'enables', 'constrains', 'collaborates_with')` · **IDX:** source & target IDs |
| **`business_concepts`** | `scenario_id: CHAR(32)?`, `department_id: CHAR(32)?`, `slug: VARCHAR(100)!`, `name: VARCHAR(150)!`, `category: VARCHAR(80)!`, `summary: TEXT!`, `detailed_explanation: TEXT?`, `formula_expression: VARCHAR(255)?`, `difficulty_level: VARCHAR(30)!` | `scenario_id → scenarios.id`, `department_id → departments.id` | **CK:** `difficulty_level IN ('foundational', 'intermediate', 'advanced')` · **IDX:** `slug`, `category`, `scenario_id`, `department_id` |
| **`concept_relationships`** | `source_concept_id: CHAR(32)!`, `target_concept_id: CHAR(32)!`, `relationship_type: VARCHAR(50)!`, `strength: NUMERIC(3,2)!`, `explanation: TEXT?` | `source_concept_id → business_concepts.id`, `target_concept_id → business_concepts.id` | **UQ:** `(relationship_type, source_concept_id, target_concept_id)` · **CK:** `source <> target`, `strength > 0 AND strength <= 1`, `relationship_type IN ('prerequisite', 'impacts', 'tradeoff', 'reinforces', 'component_of', 'contrasts_with')` · **IDX:** source & target IDs |
| **`missions`** | `scenario_id: CHAR(32)!`, `primary_concept_id: CHAR(32)?`, `code: VARCHAR(60)!`, `title: VARCHAR(200)!`, `description: TEXT!`, `mission_type: VARCHAR(40)!`, `sequence_order: INTEGER!`, `target_turn: INTEGER!`, `objectives_json: JSON!` | `scenario_id → scenarios.id`, `primary_concept_id → business_concepts.id` | **UQ:** `(code, scenario_id)`, `(scenario_id, sequence_order)` · **CK:** `mission_type IN ('concept_discovery', 'marketing_arena', 'operations', 'boardroom_crisis', 'strategy_review')`, `sequence_order >= 1`, `target_turn >= 1` · **IDX:** `scenario_id`, `primary_concept_id` |

### 3.3 Game Sessions & Deterministic Simulation State (3 Tables)

| Table | Key Columns & Types | Foreign Keys | Unique / Check Constraints & Indexes |
| :--- | :--- | :--- | :--- |
| **`game_sessions`** | `user_id: CHAR(32)!`, `scenario_id: CHAR(32)!`, `current_mission_id: CHAR(32)?`, `session_number: INTEGER!`, `status: VARCHAR(30)!`, `current_turn: INTEGER!`, `started_at: DATETIME!`, `completed_at: DATETIME?`, `settings_snapshot: JSON!` | `user_id → users.id`, `scenario_id → scenarios.id`, `current_mission_id → missions.id` | **CK:** `session_number >= 1`, `current_turn >= 1`, `status IN ('in_progress', 'paused', 'completed', 'abandoned', 'bankrupt')` · **IDX:** `user_id`, `scenario_id`, `status`, `(user_id, scenario_id, status)` |
| **`business_states`** | `session_id: CHAR(32)!`, `turn_number: INTEGER!`, `cash_balance: NUMERIC(14,2)!`, `cumulative_revenue: NUMERIC(14,2)!`, `cumulative_expenses: NUMERIC(14,2)!`, `monthly_burn_rate: NUMERIC(14,2)!`, `active_customers: INTEGER!`, `total_orders: INTEGER!`, `average_order_value: NUMERIC(10,2)!`, `customer_acquisition_cost: NUMERIC(10,2)!`, `customer_retention_rate: NUMERIC(5,2)!`, `brand_reputation: NUMERIC(5,2)!`, `market_share: NUMERIC(5,2)!`, `operational_capacity: INTEGER!`, `team_morale: NUMERIC(5,2)!`, `extra_metrics: JSON!` | `session_id → game_sessions.id` | **CK:** `turn_number >= 1`, non-negative financials/counts, percentages `0..100` · **IDX:** `ix_business_states_session_id` (unique 1:1 per session) |
| **`business_metric_snapshots`** | `session_id: CHAR(32)!`, `turn_number: INTEGER!`, `cash_balance: NUMERIC(14,2)!`, `period_revenue: NUMERIC(14,2)!`, `period_expenses: NUMERIC(14,2)!`, `net_profit: NUMERIC(14,2)!`, `active_customers: INTEGER!`, `orders_fulfilled: INTEGER!`, `customer_acquisition_cost: NUMERIC(10,2)!`, `customer_retention_rate: NUMERIC(5,2)!`, `brand_reputation: NUMERIC(5,2)!`, `market_share: NUMERIC(5,2)!`, `metrics_payload: JSON!` | `session_id → game_sessions.id` | **UQ:** `(session_id, turn_number)` · **CK:** `turn_number >= 0`, non-negative revenue/expenses/counts, percentages `0..100` · **IDX:** `ix_business_metric_snapshots_session_id` |

### 3.4 Marketing Arena (5 Tables)

| Table | Key Columns & Types | Foreign Keys | Unique / Check Constraints & Indexes |
| :--- | :--- | :--- | :--- |
| **`marketing_audiences`** | `slug: VARCHAR(60)!`, `name: VARCHAR(120)!`, `description: TEXT!`, `estimated_market_size: INTEGER!`, `avg_order_value: NUMERIC(10,2)!`, `orders_per_customer: NUMERIC(5,2)!`, `response_multiplier: NUMERIC(5,2)!`, `channel_affinities: JSON!`, `is_active: BOOLEAN!` | — | **CK:** `estimated_market_size > 0`, `avg_order_value > 0`, `orders_per_customer > 0`, `response_multiplier > 0` · **IDX:** `slug`, `is_active` |
| **`marketing_channels`** | `slug: VARCHAR(60)!`, `name: VARCHAR(120)!`, `description: TEXT!`, `cpm_inr: NUMERIC(10,2)!`, `base_ctr_percent: NUMERIC(5,2)!`, `base_conversion_rate_percent: NUMERIC(5,2)!`, `reach_ratio: NUMERIC(4,2)!`, `min_allocation_inr: NUMERIC(12,2)!`, `max_allocation_inr: NUMERIC(12,2)!`, `is_active: BOOLEAN!` | — | **CK:** `cpm_inr > 0`, `min >= 0`, `max > 0`, `reach_ratio ∈ (0, 1]`, CTR & conv `∈ (0, 100]` · **IDX:** `slug`, `is_active` |
| **`campaigns`** | `session_id: CHAR(32)!`, `user_id: CHAR(32)?`, `mission_id: CHAR(32)?`, `audience_id: CHAR(32)?`, `decision_id: CHAR(32)?`, `name: VARCHAR(150)!`, `objective: VARCHAR(60)!`, `target_segment: VARCHAR(100)!`, `total_budget: NUMERIC(14,2)!`, `spent_budget: NUMERIC(14,2)!`, `start_turn: INTEGER!`, `end_turn: INTEGER?`, `status: VARCHAR(30)!`, `launch_idempotency_key: VARCHAR(128)?`, `launched_at: DATETIME?`, `performance_summary: JSON!` | `session_id`, `user_id`, `mission_id`, `audience_id`, `decision_id` | **UQ:** `(launch_idempotency_key, session_id)` · **CK:** `total_budget > 0`, `0 <= spent_budget <= total_budget`, `status IN ('draft', 'active', 'paused', 'completed', 'cancelled')`, `objective IN ('awareness', 'acquisition', 'retention', 'reactivation', 'crisis_recovery')` · **IDX:** `session_id`, `user_id`, `mission_id`, `audience_id`, `status` |
| **`campaign_allocations`** | `campaign_id: CHAR(32)!`, `channel: VARCHAR(60)!`, `allocated_amount: NUMERIC(14,2)!`, `allocation_percentage: NUMERIC(5,2)!`, `estimated_impressions/reach/clicks/conversions: INTEGER!`, `actual_impressions/clicks/conversions: INTEGER!`, `conversion_rate_percent: NUMERIC(5,2)!`, `actual_cac: NUMERIC(10,2)?`, `actual_revenue: NUMERIC(14,2)!`, `actual_roi: NUMERIC(8,2)?` | `campaign_id → campaigns.id` | **UQ:** `(campaign_id, channel)` · **CK:** `channel IN ('social_media', 'search_ads', 'influencer', 'referral', 'local_events', 'discount_coupons', 'pr_media', 'content_marketing')`, non-negative counts/amounts, percentages `0..100` · **IDX:** `campaign_id` |
| **`campaign_execution_results`** | `campaign_id: CHAR(32)!`, `session_id: CHAR(32)!`, `user_id: CHAR(32)!`, `executed_turn: INTEGER!`, `total_spent: NUMERIC(14,2)!`, `total_impressions/reach/clicks: INTEGER!`, `blended_conversion_rate: NUMERIC(5,2)!`, `customers_acquired: INTEGER!`, `blended_cac: NUMERIC(10,2)!`, `demand_generated/orders_fulfilled/unfulfilled_orders: INTEGER!`, `attributable_revenue: NUMERIC(14,2)!`, `marketing_roi: NUMERIC(8,2)!`, `cash_before/cash_after: NUMERIC(14,2)!`, `satisfaction_before/after: NUMERIC(5,2)!`, `capacity_constrained: BOOLEAN!`, `insights_json: JSON!` | `campaign_id → campaigns.id`, `session_id → game_sessions.id`, `user_id → users.id` | **CK:** `executed_turn >= 1`, non-negative counts/amounts, satisfaction & conversion `0..100` · **IDX:** `campaign_id`, `session_id`, `user_id` |

### 3.5 Decisions & Boardroom Crisis (6 Tables)

| Table | Key Columns & Types | Foreign Keys | Unique / Check Constraints & Indexes |
| :--- | :--- | :--- | :--- |
| **`student_decisions`** | `session_id: CHAR(32)!`, `user_id: CHAR(32)!`, `mission_id: CHAR(32)?`, `crisis_event_id: CHAR(32)?`, `turn_number: INTEGER!`, `idempotency_key: VARCHAR(128)?`, `decision_type: VARCHAR(50)!`, `summary: VARCHAR(300)!`, `rationale: TEXT?`, `financial_impact: NUMERIC(14,2)!`, `decision_payload: JSON!`, `outcome_payload: JSON!` | `session_id`, `user_id`, `mission_id`, `crisis_event_id` | **UQ:** `(idempotency_key, session_id)` · **CK:** `turn_number >= 1`, `decision_type IN ('pricing', 'marketing', 'operations', 'hiring', 'funding', 'crisis_response', 'product', 'strategy')` · **IDX:** `session_id`, `user_id`, `(session_id, turn_number)`, `decision_type`, `mission_id`, `crisis_event_id` |
| **`crisis_events`** | `session_id: CHAR(32)!`, `user_id: CHAR(32)?`, `mission_id: CHAR(32)?`, `crisis_code: VARCHAR(60)!`, `category: VARCHAR(40)?`, `title: VARCHAR(200)!`, `description: TEXT!`, `severity: VARCHAR(20)!`, `triggered_turn: INTEGER!`, `resolved_turn: INTEGER?`, `status: VARCHAR(30)!`, `trigger_metrics: JSON!`, `contributing_decision_ids: JSON!`, `impact_summary: JSON!` | `session_id`, `user_id`, `mission_id` | **CK:** `severity IN ('low', 'medium', 'high', 'critical')`, `status IN ('active', 'mitigated', 'resolved', 'escalated', 'expired')`, `category IN ('financial', 'operational', 'customer_satisfaction', 'marketing_demand', 'human_resource', 'technology')`, `resolved_turn >= triggered_turn` · **IDX:** `session_id`, `user_id`, `status`, `category` |
| **`boardroom_reports`** | `crisis_event_id: CHAR(32)!`, `session_id: CHAR(32)!`, `user_id: CHAR(32)!`, `turn_number: INTEGER!`, `headline: VARCHAR(200)!`, `crisis_summary: TEXT!`, `triggering_conditions: JSON!`, `financial_metrics: JSON!`, `operational_metrics: JSON!`, `customer_impact: JSON!`, `department_impact: JSON!`, `contributing_decisions: JSON!`, `business_risks: JSON!` | `crisis_event_id`, `session_id`, `user_id` | **CK:** `turn_number >= 1` · **IDX:** `crisis_event_id`, `session_id`, `user_id` |
| **`stakeholder_reports`** | `session_id: CHAR(32)!`, `crisis_event_id: CHAR(32)?`, `turn_number: INTEGER!`, `stakeholder_role: VARCHAR(60)!`, `stakeholder_name: VARCHAR(120)!`, `title: VARCHAR(200)!`, `content: TEXT!`, `sentiment: VARCHAR(20)!`, `is_read: BOOLEAN!` | `session_id`, `crisis_event_id` | **CK:** `stakeholder_role IN ('investor', 'co_founder', 'operations_lead', 'marketing_lead', 'customer_voice', 'board_member', 'regulator', 'cfo', 'coo', 'cmo', 'hr_lead', 'tech_lead')`, `sentiment IN ('positive', 'neutral', 'concerned', 'critical')` · **IDX:** `session_id`, `crisis_event_id` |
| **`crisis_response_options`** | `crisis_event_id: CHAR(32)!`, `option_code: VARCHAR(60)!`, `title: VARCHAR(200)!`, `description: TEXT!`, `strategy_type: VARCHAR(50)!`, `estimated_cost: NUMERIC(14,2)!`, `expected_effects: JSON!`, `risk_level: VARCHAR(20)!`, `resolution_outcome: VARCHAR(30)!` | `crisis_event_id → crisis_events.id` | **UQ:** `(crisis_event_id, option_code)` · **CK:** `estimated_cost >= 0`, `risk_level IN ('low', 'medium', 'high')`, `resolution_outcome IN ('resolved', 'mitigated', 'escalated')` · **IDX:** `crisis_event_id` |
| **`crisis_responses`** | `crisis_event_id: CHAR(32)!`, `response_option_id: CHAR(32)!`, `session_id: CHAR(32)!`, `user_id: CHAR(32)!`, `decision_id: CHAR(32)?`, `idempotency_key: VARCHAR(128)?`, `executed_turn: INTEGER!`, `reasoning: TEXT!`, `cost_incurred: NUMERIC(14,2)!`, `outcome_status: VARCHAR(30)!`, `state_before: JSON!`, `state_after: JSON!`, `consequences_json: JSON!` | `crisis_event_id`, `response_option_id`, `session_id`, `user_id`, `decision_id` | **UQ:** `(idempotency_key, session_id)` · **CK:** `cost_incurred >= 0`, `executed_turn >= 1`, `outcome_status IN ('resolved', 'mitigated', 'escalated')` · **IDX:** `crisis_event_id`, `session_id`, `user_id` |

### 3.6 AI Persistence, Reflections, Frameworks, Missions & Results (6 Tables)

| Table | Key Columns & Types | Foreign Keys | Unique / Check Constraints & Indexes |
| :--- | :--- | :--- | :--- |
| **`agent_interactions`** | `session_id: CHAR(32)!`, `user_id: CHAR(32)!`, `mission_id: CHAR(32)?`, `turn_number: INTEGER!`, `agent_type: VARCHAR(50)!`, `interaction_type: VARCHAR(40)!`, `user_prompt: TEXT!`, `agent_response: TEXT!`, `context_snapshot: JSON!`, `tokens_used: INTEGER?`, `latency_ms: INTEGER?`, `provider_model: VARCHAR(100)?`, `status: VARCHAR(30)!` | `session_id`, `user_id`, `mission_id` | **CK:** `agent_type IN ('orchestrator', 'concept_connector', 'mentor', 'market_analyst', 'boardroom_challenger', 'evaluator')`, `interaction_type IN ('chat', 'hint', 'feedback', 'crisis_briefing', 'debrief', 'concept_connection', 'evaluation')`, `status IN ('succeeded', 'failed')`, `tokens_used >= 0`, `latency_ms >= 0` · **IDX:** `session_id`, `user_id`, `agent_type`, `(session_id, agent_type, created_at)` |
| **`learner_reflections`** | `session_id: CHAR(32)!`, `user_id: CHAR(32)!`, `mission_id: CHAR(32)?`, `decision_id: CHAR(32)?`, `decision_made: TEXT!`, `decision_reasoning: TEXT!`, `expected_outcome: TEXT!`, `actual_outcome: TEXT!`, `key_learning: TEXT!`, `next_time_change: TEXT!`, `revision_number: INTEGER!`, `revision_history: JSON!` | `session_id`, `user_id`, `mission_id`, `decision_id` | **CK:** `revision_number >= 1` · **IDX:** `session_id`, `user_id`, `mission_id`, `decision_id` |
| **`learning_evaluations`** | `session_id: CHAR(32)!`, `user_id: CHAR(32)!`, `decision_id: CHAR(32)?`, `concept_id: CHAR(32)?`, `reflection_id: CHAR(32)?`, `supersedes_evaluation_id: CHAR(32)?`, `source_submission_hash: VARCHAR(64)?`, `evaluation_version: INTEGER!`, `is_latest: BOOLEAN!`, `evaluation_scope: VARCHAR(40)!`, `score: NUMERIC(5,2)!`, `mastery_level: VARCHAR(30)!`, `strengths: TEXT?`, `improvements: TEXT?`, `rubric_breakdown: JSON!` | `session_id`, `user_id`, `decision_id`, `concept_id`, `reflection_id`, `supersedes_evaluation_id → learning_evaluations.id` | **UQ:** `(session_id, source_submission_hash)` · **CK:** `score BETWEEN 0 AND 100`, `mastery_level IN ('novice', 'developing', 'proficient', 'mastery')`, `evaluation_scope IN ('decision', 'mission', 'concept', 'crisis', 'session_final')`, `evaluation_version >= 1` · **IDX:** `session_id`, `user_id`, `is_latest`, `concept_id`, `decision_id`, `reflection_id` |
| **`session_mission_progress`** | `session_id: CHAR(32)!`, `mission_id: CHAR(32)!`, `user_id: CHAR(32)!`, `status: VARCHAR(30)!`, `started_at: DATETIME?`, `completed_at: DATETIME?`, `completion_evidence: JSON!` | `session_id`, `mission_id`, `user_id` | **UQ:** `(mission_id, session_id)` · **CK:** `status IN ('locked', 'in_progress', 'completed')` · **IDX:** `session_id`, `mission_id`, `user_id` |
| **`framework_analyses`** | `session_id: CHAR(32)!`, `user_id: CHAR(32)!`, `mission_id: CHAR(32)?`, `framework_type: VARCHAR(40)!`, `title: VARCHAR(200)!`, `content_json: JSON!`, `calculated_metrics_json: JSON!`, `summary_notes: TEXT!`, `revision_number: INTEGER!`, `revision_history: JSON!` | `session_id`, `user_id`, `mission_id` | **CK:** `revision_number >= 1`, `framework_type IN ('swot', 'customer_segmentation', 'break_even')` · **IDX:** `session_id`, `user_id`, `mission_id`, `framework_type` |
| **`session_results`** | `session_id: CHAR(32)!`, `user_id: CHAR(32)!`, `scenario_id: CHAR(32)!`, `final_cash_balance: NUMERIC(14,2)!`, `total_revenue: NUMERIC(14,2)!`, `total_profit: NUMERIC(14,2)!`, `final_market_share: NUMERIC(5,2)!`, `overall_score/financial_score/marketing_score/crisis_score/learning_mastery_score: NUMERIC(5,2)!`, `outcome_status: VARCHAR(30)!`, `executive_summary: TEXT?`, `highlights_json: JSON!` | `session_id`, `user_id`, `scenario_id` | **CK:** `outcome_status IN ('thriving', 'sustainable', 'struggling', 'bankrupt', 'incomplete')`, `total_revenue >= 0`, all scores & share `0..100` · **IDX:** `session_id`, `user_id`, `scenario_id` |

### 3.7 Educator Classrooms, Assignment Submissions & Admin Governance (5 Tables)

| Table | Key Columns & Types | Foreign Keys | Unique / Check Constraints & Indexes |
| :--- | :--- | :--- | :--- |
| **`classrooms`** | `educator_id: CHAR(32)!`, `scenario_id: CHAR(32)!`, `name: VARCHAR(150)!`, `description: TEXT?`, `institution: VARCHAR(200)?`, `join_code: VARCHAR(24)!`, `is_active: BOOLEAN!` | `educator_id → users.id`, `scenario_id → scenarios.id` | **IDX:** `educator_id`, `scenario_id`, `join_code` (unique) |
| **`classroom_memberships`** | `classroom_id: CHAR(32)!`, `student_id: CHAR(32)!`, `status: VARCHAR(20)!`, `invited_by_id: CHAR(32)?`, `joined_at: DATETIME?`, `revoked_at: DATETIME?` | `classroom_id`, `student_id`, `invited_by_id` | **UQ:** `(classroom_id, student_id)` · **CK:** `status IN ('invited', 'pending', 'approved', 'revoked')` · **IDX:** `classroom_id`, `student_id` |
| **`classroom_assignments`** | `classroom_id: CHAR(32)!`, `scenario_id: CHAR(32)!`, `mission_id: CHAR(32)?`, `title: VARCHAR(200)!`, `instructions: TEXT?`, `due_at: DATETIME?`, `is_published: BOOLEAN!`, `created_by_id: CHAR(32)?` | `classroom_id`, `scenario_id`, `mission_id`, `created_by_id` | **IDX:** `ix_classroom_assignments_classroom_id` |
| **`assignment_submissions`** | `assignment_id: CHAR(32)!`, `classroom_id: CHAR(32)!`, `student_id: CHAR(32)!`, `game_session_id: CHAR(32)?`, `submission_notes: TEXT!`, `status: VARCHAR(20)!`, `submitted_at: DATETIME!` | `assignment_id`, `classroom_id`, `student_id`, `game_session_id` | **UQ:** `(assignment_id, student_id)` · **CK:** `status IN ('submitted', 'reviewed')` · **IDX:** `assignment_id`, `classroom_id`, `student_id` |
| **`admin_audit_logs`** | `actor_user_id: CHAR(32)?`, `action: VARCHAR(100)!`, `target_type: VARCHAR(60)!`, `target_id: VARCHAR(100)?`, `details_json: JSON!` | `actor_user_id → users.id` | **IDX:** `action`, `actor_user_id` (append-only privileged audit trail) |

### 3.8 Generic Multi-Industry Startup Platform, Tutorial & Specialist Advisors (6 Tables — Migration `20261213_0012`)

| Table | Key Columns & Types | Foreign Keys | Unique / Check Constraints & Indexes |
| :--- | :--- | :--- | :--- |
| **`industry_configurations`** | `code: VARCHAR(60)!`, `name: VARCHAR(120)!`, `description: TEXT!`, `revenue_model: VARCHAR(50)!`, `default_currency: VARCHAR(3)!`, `pricing_unit_label: VARCHAR(80)!`, `capacity_unit_label: VARCHAR(80)!`, `default_departments_json`, `simulation_defaults_json`, `kpi_definitions_json`, `crisis_rules_json`, `mission_templates_json`, `is_active: BOOLEAN!` | — | **UQ:** `code` · **CK:** `revenue_model IN ('commission_delivery', 'subscription_saas', 'transaction_fintech', 'course_edtech', 'ecommerce_margin', 'agri_yield_sales', 'generic_unit_sales')` · **IDX:** `code`, `is_active` |
| **`startups`** | `owner_user_id`, `industry_config_id`, `scenario_id`, `name`, `slug`, `tagline`, `idea_summary`, `problem_statement`, `target_customers`, `proposed_solution`, `industry_name`, `business_model_type`, `geographic_market`, `revenue_model`, `initial_capital: NUMERIC(14,2)!`, `currency_code`, `is_tutorial: BOOLEAN!`, `status`, `configuration_json`, `assumptions_json` | `owner_user_id → users.id`, `industry_config_id → industry_configurations.id`, `scenario_id → scenarios.id` | **UQ:** `slug` · **CK:** `initial_capital > 0`, `status IN ('draft', 'active', 'archived')` · **IDX:** `owner_user_id`, `industry_config_id`, `scenario_id`, `slug`, `status` |
| **`startup_memberships`** | `startup_id`, `user_id`, `member_role`, `is_active` | `startup_id → startups.id`, `user_id → users.id` | **UQ:** `(startup_id, user_id)` · **CK:** `member_role IN ('founder', 'co_founder', 'operator', 'viewer')` · **IDX:** `startup_id`, `user_id` |
| **`startup_business_models`** | `startup_id`, `value_proposition`, `customer_segments_json`, `channels_json`, `customer_relationships_json`, `revenue_streams_json`, `key_resources_json`, `key_activities_json`, `key_partners_json`, `cost_structure_json`, `products_services_json`, `competitor_assumptions_json`, `key_risks_json`, `ai_recommendations_json`, `follow_up_questions_json`, `user_approved: BOOLEAN!`, `approved_at`, `revision_number: INTEGER!` | `startup_id → startups.id` | **UQ:** `startup_id` · **CK:** `revision_number >= 1` · **IDX:** `startup_id` |
| **`tutorial_progress`** | `user_id`, `startup_id?`, `session_id?`, `tutorial_slug`, `current_lesson: INTEGER!`, `completed_lessons_json`, `skipped_lessons_json`, `status`, `started_at`, `completed_at`, `restart_count: INTEGER!` | `user_id → users.id`, `startup_id → startups.id`, `session_id → game_sessions.id` | **UQ:** `(user_id, tutorial_slug)` · **CK:** `current_lesson BETWEEN 1 AND 9`, `status IN ('not_started', 'in_progress', 'paused', 'completed')`, `restart_count >= 0` · **IDX:** `user_id` |
| **`advisor_recommendations`** | `startup_id?`, `session_id`, `user_id`, `interaction_id?`, `advisor_role`, `turn_number: INTEGER!`, `summary`, `recommendations_json`, `cited_metrics_json`, `assumptions_json`, `missing_info_json`, `status` | `startup_id → startups.id`, `session_id → game_sessions.id`, `user_id → users.id`, `interaction_id → agent_interactions.id` | **CK:** `advisor_role IN ('strategy', 'finance', 'marketing', 'operations', 'hr', 'technology')`, `turn_number >= 1`, `status IN ('pending_review', 'approved', 'dismissed')` · **IDX:** `startup_id`, `session_id`, `user_id`, `advisor_role` |

---

## 4. Data Ownership, Isolation & Classroom Relationships

- **Learner Session Isolation:** Every session-scoped table carries `session_id` (and `user_id`). Services verify `game_session.user_id == current_user.id` before reading or mutating any session, decision, campaign, crisis, reflection, framework, or AI record.
- **Educator Classroom Isolation:** Classrooms are scoped to `classrooms.educator_id`. Only the owning educator (or `admin`) can list memberships, approve/revoke students, publish assignments, view all submissions, or read cohort analytics.
- **Pending Student Protection:** Students joining via `join_code` start with `classroom_memberships.status = 'pending'`. Until explicitly approved by the educator (`status = 'approved'`), `GET /assignments` and `POST /submissions` return `403 Forbidden`.
- **Submission Ownership:** `assignment_submissions` enforces `UNIQUE (assignment_id, student_id)` and validates that any linked `game_session_id` belongs to the submitting `student_id`.

---

## 5. Simulation, Financial & AI Persistence Architecture

- **Authoritative Financial Ledger:** `business_states` stores the current state of each session, while `business_metric_snapshots` stores an immutable turn-by-turn history starting at `turn_number = 0` (`₹5,00,000.00`).
- **AI Auditability & Deduplication:**
  - `agent_interactions` persists every prompt, structured JSON response, `provider_model`, `tokens_used`, and `latency_ms`—also powering daily per-user and global token budget queries.
  - `learning_evaluations` enforces `UNIQUE (session_id, source_submission_hash)` to block duplicate grading of identical text while preserving full historical versions (`evaluation_version`, `is_latest`, `supersedes_evaluation_id`).

---

## 6. Alembic Migration History (11 Linear Revisions)

All migrations live in `backend/alembic/versions/` forming a single linear chain with zero branches:

| # | Revision ID | Down Revision | Description |
| :--- | :--- | :--- | :--- |
| 1 | `20261212_0001` | `None` | Initial 17 core tables (`users`, `learner_profiles`, `scenarios`, `business_concepts`, `concept_relationships`, `missions`, `game_sessions`, `business_states`, `business_metric_snapshots`, `campaigns`, `campaign_allocations`, `student_decisions`, `crisis_events`, `stakeholder_reports`, `agent_interactions`, `learning_evaluations`, `session_results`) |
| 2 | `20261212_0002` | `20261212_0001` | Add `auth_sessions` for refresh-token rotation and token-family revocation |
| 3 | `20261212_0003` | `20261212_0002` | Add `departments`, `department_relationships`, concept `department_id`, and decision idempotency |
| 4 | `20261212_0004` | `20261212_0003` | Add `marketing_audiences`, `marketing_channels`, `campaign_execution_results`, and campaign launch idempotency |
| 5 | `20261212_0005` | `20261212_0004` | Add `boardroom_reports`, `crisis_response_options`, `crisis_responses`; extend `crisis_events` & `stakeholder_reports` |
| 6 | `20261212_0006` | `20261212_0005` | Extend `agent_interactions` for specialized agents and Gemini provider metadata |
| 7 | `20261212_0007` | `20261212_0006` | Add `learner_reflections`, `session_mission_progress`, and evaluation versioning columns |
| 8 | `20261212_0008` | `20261212_0007` | Add `framework_analyses` for SWOT, Customer Segmentation, and Break-Even |
| 9 | `20261213_0009` | `20261212_0008` | Add `classrooms`, `classroom_memberships`, `classroom_assignments`, `admin_audit_logs` |
| 10 | `20261213_0010` | `20261213_0009` | Add `updated_at` timestamp column to `admin_audit_logs` |
| 11 | `20261213_0011` | `20261213_0010` | Add `assignment_submissions` for student assignment submissions |
| 12 | `20261213_0012` | `20261213_0011` | Add `industry_configurations`, `startups`, `startup_memberships`, `startup_business_models`, `tutorial_progress`, `advisor_recommendations`, `game_sessions.startup_id`, and extended `agent_interactions` constraints (**current `head`**) |

---

## 7. Transaction Management & Concurrency Controls

- **Unit-of-Work Pattern:** FastAPI `get_db` yields a scoped SQLAlchemy `Session`; services commit atomically and call `db.rollback()` on any `IntegrityError` or domain validation failure.
- **Row-Level Locking (`SELECT FOR UPDATE`):** Turn decisions (`session_service.py`), campaign launches (`marketing_service.py`), and crisis responses (`crisis_service.py`) acquire row locks on `game_sessions` and `business_states` before reading balances or mutating state.
- **Idempotency Constraints:** Duplicate retries carrying the same `Idempotency-Key` hit PostgreSQL composite unique indexes and cleanly return `409 Conflict` without double-charging cash or advancing turns twice.

---

## 8. Database Initialization & Seed Data

- **Docker Startup:** The one-shot `migrate` service executes `alembic upgrade head` before `backend` starts.
- **Idempotent Seeding:** On first scenario/marketing catalog access, backend services idempotently seed:
  - **QuickBite Bengaluru** (`slug="quickbite-bengaluru"`, `₹5,00,000.00` seed capital, 8 turns)
  - **5 Departments** (*Marketing, Finance, Operations, HR, Technology*) + inter-department relationships
  - **Business Concepts** + weighted `concept_relationships`
  - **5 Ordered Missions**
  - **5 Marketing Audiences** + **Marketing Channels** with documented CPM/CTR/conversion bounds

---

## 9. Backup, Restore & Disaster Recovery

Implemented in `ops/backup/` and executed by the `ventureverse-backup` container (`postgres:18-alpine`):

- **Backup Script (`ops/backup/backup_postgres.sh`):**
  - Uses atomic lock-file protection to prevent overlapping runs.
  - Runs `pg_dump --format=custom --compress=6` into `/backups/ventureverse_YYYYMMDDTHHMMSSZ.dump`.
  - Verifies archive structure immediately via `pg_restore --list` and writes a `.sha256` checksum file.
  - Supports optional AES-256-CBC encryption (`BACKUP_ENCRYPTION_KEY`) and optional S3-compatible upload (`BACKUP_S3_BUCKET`).
  - Prunes local dumps older than `BACKUP_RETENTION_DAYS` (default `7`).
- **Isolated Restore Verification (`ops/backup/verify_restore.sh`):**
  - Verifies SHA-256 checksum, restores the latest dump into a temporary database (`ventureverse_restore_verify`), confirms `alembic_version` (`20261213_0011`) and table counts, and drops the temporary DB—never touching the live `ventureverse` database.
- **Target Objectives:** RPO ≤ 24 hours (configurable via `BACKUP_INTERVAL_SECONDS=86400`), RTO ≤ 15 minutes for single-node PostgreSQL restore.

```powershell
# On-demand verified backup
docker compose exec -T backup sh /scripts/backup_postgres.sh

# Non-destructive isolated restore verification
docker compose exec -T backup sh /scripts/verify_restore.sh ventureverse_restore_verify
```

---

## 10. Data Retention, Integrity & Limitations

- **Retention:** User sessions, snapshots, evaluations, reflections, submissions, and `admin_audit_logs` are retained indefinitely for academic auditability; expired/revoked `auth_sessions` remain stored to preserve token-family reuse detection.
- **Limitations:**
  - **Single-Node PostgreSQL:** Docker Compose deploys a single primary PostgreSQL 18 container with a named volume (`ventureverse_pgdata`); streaming read replicas and automated failover (e.g., Patroni/RDS Multi-AZ) are not configured in this repository.
  - **Offsite S3 Upload:** The backup script supports `BACKUP_S3_BUCKET`, but uploading to S3/R2 requires external cloud credentials and a custom backup image with `awscli` installed.
  - **Soft Delete / GDPR Erasure Automation:** No automated user-erasure pipeline is implemented yet; account deactivation currently uses `users.is_active = False`.


---

## DATABASE ARCHITECTURE AND DATA MODEL DESIGN

> **Baseline Reconciliation Note (Code as Source of Truth):** Earlier sections (Sections 2, 3, and 6) documented the v1.0 34-table / 11-migration schema. Migration `20261213_0012_generic_startup_platform.py` added **6 normalized tables** (`industry_configurations`, `startups`, `startup_memberships`, `startup_business_models`, `tutorial_progress`, `advisor_recommendations`) and `game_sessions.startup_id`, bringing the actual verified schema to **40 normalized application tables** (+ `alembic_version` = **41 tables total**) across **9 SQLAlchemy ORM modules** and **12 linear Alembic revisions**.
> **Cross-References:** See [BACKEND_DOCUMENTATION.md](./BACKEND_DOCUMENTATION.md#backend-system-architecture), [AI_AGENTS_DOCUMENTATION.md](./AI_AGENTS_DOCUMENTATION.md#ai-agent-system-architecture), and [FRONTEND_DOCUMENTATION.md](./FRONTEND_DOCUMENTATION.md#frontend-system-architecture).

### 1. Database Architecture Overview

```mermaid
flowchart LR
    API["FastAPI Request<br/>(get_db dependency)"] --> POOL["SQLAlchemy 2.x Engine & Pool<br/>(postgresql+psycopg · pool_pre_ping=True)"]
    POOL --> PG[("PostgreSQL 18<br/>40 App Tables + alembic_version<br/>Exact NUMERIC · CHECK/UNIQUE · SELECT FOR UPDATE")]
    API --> REDIS[("Redis 7<br/>Ephemeral Sliding-Window Rate Limits Only<br/>Never Stores Source-of-Truth Financial Data")]
    ALEMBIC["Alembic Migrations<br/>(12 Linear Revisions -> 20261213_0012)"] --> PG
    BKP["ventureverse-backup<br/>pg_dump --format=custom + SHA-256"] --> PG
```

- **PostgreSQL 18 (`postgresql+psycopg://`):** Authoritative persistent store for all identity, startup, simulation, marketing, crisis, AI audit, learning evaluation, and classroom records.
- **SQLAlchemy 2.x ORM (`backend/app/database/base.py`, `session.py`, `app/models/`):** Declarative mapped models (`Mapped[...]`, `mapped_column(...)`) using `UUIDMixin` (`Uuid` PKs), `TimestampMixin` (`created_at`, `updated_at`), and `JSONBType` (`JSONB` on PostgreSQL, `JSON` fallback in test harnesses).
- **Zero `FLOAT` Financial Columns:** Every monetary value, rate, percentage, and score uses exact PostgreSQL `NUMERIC(p, s)` mapped to Python `Decimal`.
- **Redis 7 Separation:** Redis stores **only** ephemeral sliding-window rate-limit keys (auth login/register and AI endpoints) with TTL expiration. All durable business state, refresh-token hashes (`auth_sessions`), and daily AI token budgets live in PostgreSQL.

### 2. Complete Entity Architecture — Multi-Industry Platform Tables (Tables 35–40, Added in `20261213_0012`)

Combined with the 34 core tables documented in Section 3 above, these 6 tables in `backend/app/models/startup.py` complete the **40-table** schema:

| Table | Purpose | Key Columns & Nullability (`!` NOT NULL, `?` Nullable) | Foreign Keys & Cascades | Constraints, Indexes & Ownership |
| :--- | :--- | :--- | :--- | :--- |
| **`industry_configurations`** | Reusable economic, KPI, crisis & mission rules for 7+ industries | `code: VARCHAR(60)!`, `name: VARCHAR(120)!`, `description: TEXT!`, `revenue_model: VARCHAR(50)!`, `default_currency: VARCHAR(3)!`, `pricing_unit_label: VARCHAR(80)!`, `capacity_unit_label: VARCHAR(80)!`, `default_departments_json: JSONB!`, `simulation_defaults_json: JSONB!`, `kpi_definitions_json: JSONB!`, `crisis_rules_json: JSONB!`, `mission_templates_json: JSONB!`, `is_active: BOOLEAN!` | — | **CK:** `revenue_model IN ('commission_delivery', 'subscription_saas', 'transaction_fintech', 'course_edtech', 'ecommerce_margin', 'agri_yield_sales', 'generic_unit_sales')` · **IDX:** `code` (unique), `is_active` · **Access:** Public catalog read (authenticated) |
| **`startups`** | Independent user-created or tutorial ventures running on the generic engine | `owner_user_id: UUID!`, `industry_config_id: UUID!`, `scenario_id: UUID!`, `name: VARCHAR(160)!`, `slug: VARCHAR(120)!`, `tagline: VARCHAR(300)?`, `idea_summary: TEXT!`, `problem_statement: TEXT?`, `target_customers: TEXT?`, `proposed_solution: TEXT?`, `industry_name: VARCHAR(100)!`, `business_model_type: VARCHAR(60)!`, `geographic_market: VARCHAR(120)!`, `revenue_model: VARCHAR(60)!`, `initial_capital: NUMERIC(14,2)!`, `currency_code: VARCHAR(3)!`, `is_tutorial: BOOLEAN!`, `status: VARCHAR(20)!`, `configuration_json: JSONB!`, `assumptions_json: JSONB!` | `owner_user_id → users.id (CASCADE)`, `industry_config_id → industry_configurations.id (RESTRICT)`, `scenario_id → scenarios.id (RESTRICT)` | **CK:** `initial_capital > 0`, `status IN ('draft', 'active', 'archived')` · **IDX:** `slug` (unique), `owner_user_id`, `industry_config_id`, `scenario_id`, `status` · **Ownership:** Owner + active `startup_memberships` only (`403` otherwise) |
| **`startup_memberships`** | Authorized founders/collaborators on a startup | `startup_id: UUID!`, `user_id: UUID!`, `member_role: VARCHAR(30)!`, `is_active: BOOLEAN!` | `startup_id → startups.id (CASCADE)`, `user_id → users.id (CASCADE)` | **UQ:** `(startup_id, user_id)` · **CK:** `member_role IN ('founder', 'co_founder', 'operator', 'viewer')` · **IDX:** `startup_id`, `user_id` · **Ownership:** Enforces multi-user startup isolation |
| **`startup_business_models`** | Editable Business Model Canvas, AI assumptions & explicit founder approval | `startup_id: UUID!`, `value_proposition: TEXT!`, 12 structured `*_json: JSONB!` canvas/assumption lists, `user_approved: BOOLEAN!`, `approved_at: TIMESTAMPTZ?`, `revision_number: INTEGER!` | `startup_id → startups.id (CASCADE)` | **UQ:** `startup_id` (1:1 per startup) · **CK:** `revision_number >= 1` · **Ownership:** Inherited from `startups` |
| **`tutorial_progress`** | Independent per-user 9-lesson QuickBite Bengaluru tutorial state | `user_id: UUID!`, `startup_id: UUID?`, `session_id: UUID?`, `tutorial_slug: VARCHAR(100)!`, `current_lesson: INTEGER!`, `completed_lessons_json: JSONB!`, `skipped_lessons_json: JSONB!`, `status: VARCHAR(20)!`, `started_at: TIMESTAMPTZ?`, `completed_at: TIMESTAMPTZ?`, `restart_count: INTEGER!` | `user_id → users.id (CASCADE)`, `startup_id → startups.id (SET NULL)`, `session_id → game_sessions.id (SET NULL)` | **UQ:** `(user_id, tutorial_slug)` · **CK:** `current_lesson BETWEEN 1 AND 9`, `status IN ('not_started', 'in_progress', 'paused', 'completed')`, `restart_count >= 0` · **Ownership:** Strictly `user_id == current_user.id` |
| **`advisor_recommendations`** | Persisted recommendations from the 6 Specialist AI Advisors | `startup_id: UUID?`, `session_id: UUID!`, `user_id: UUID!`, `interaction_id: UUID?`, `advisor_role: VARCHAR(30)!`, `turn_number: INTEGER!`, `summary: TEXT!`, `recommendations_json: JSONB!`, `cited_metrics_json: JSONB!`, `assumptions_json: JSONB!`, `missing_info_json: JSONB!`, `status: VARCHAR(20)!` | `startup_id → startups.id (SET NULL)`, `session_id → game_sessions.id (CASCADE)`, `user_id → users.id (CASCADE)`, `interaction_id → agent_interactions.id (SET NULL)` | **CK:** `advisor_role IN ('strategy', 'finance', 'marketing', 'operations', 'hr', 'technology')`, `turn_number >= 1`, `status IN ('pending_review', 'approved', 'dismissed')` · **IDX:** `startup_id`, `session_id`, `user_id`, `advisor_role` · **Ownership:** Strictly `user_id == current_user.id` |

- **Column Extension on Existing Table (`game_sessions`):** Added nullable `startup_id: UUID FK → startups.id (ON DELETE SET NULL)` (indexed) so every simulation session links cleanly to its parent `Startup` while remaining backward-compatible with QuickBite sessions.

### 3. Multi-Industry Startup, Tutorial & Advisor ER Diagram

*(Complements the 34-table Core ERD in Section 2 above.)*

```mermaid
erDiagram
    users ||--o{ startups : "owns"
    users ||--o{ startup_memberships : "collaborates via"
    users ||--o{ tutorial_progress : "tracks 9 lessons"
    users ||--o{ advisor_recommendations : "receives"

    industry_configurations ||--o{ startups : "configures economics"
    scenarios ||--o{ startups : "base scenario"

    startups ||--o{ startup_memberships : "authorizes members"
    startups ||--o| startup_business_models : "defines canvas"
    startups ||--o{ game_sessions : "launches sessions"
    startups ||--o{ tutorial_progress : "tutorial venture"
    startups ||--o{ advisor_recommendations : "scoped advice"

    game_sessions ||--o{ advisor_recommendations : "turn advice"
    game_sessions ||--o{ agent_interactions : "logs AI calls"
    agent_interactions ||--o| advisor_recommendations : "audit link"
```

### 4. End-to-End Data Lifecycle

1. **Registration:** `POST /api/v1/auth/register` atomically inserts `users`, `learner_profiles`, and `auth_sessions`.
2. **Startup Idea & Approval:** `POST /api/v1/startups/analyze-idea` inserts `startups(status='draft')`, `startup_memberships(role='founder')`, and `startup_business_models(user_approved=false)`. Only after `POST /api/v1/startups/{id}/approve` flips `user_approved=true` and `status='active'` are `game_sessions` and `business_states` instantiated.
3. **Simulation & Department Activity:** Decisions lock `game_sessions` + `business_states` (`SELECT FOR UPDATE`), insert `student_decisions` + `business_metric_snapshots`, and update `business_states`. Marketing launches write `campaigns`, `campaign_allocations`, `campaign_execution_results`; crises write `crisis_events`, `boardroom_reports`, `stakeholder_reports`, `crisis_response_options`, `crisis_responses`.
4. **AI & Learning Analytics:** AI calls write `agent_interactions`, `learning_evaluations`, and `advisor_recommendations`; reflections write `learner_reflections`; completion freezes `session_results`. Classroom submissions write `assignment_submissions` aggregated in educator analytics.

### 5. Data Isolation & Integrity

- **User & Startup Isolation:** Every session, reflection, evaluation, and advisor query filters by `user_id == current_user.id`. Startup queries verify `owner_user_id == current_user.id` or an active row in `startup_memberships` (`403 Forbidden` on cross-user access).
- **Classroom Isolation:** Pending students in `classroom_memberships(status='pending')` are blocked (`403`) from listing `classroom_assignments` or submitting `assignment_submissions` until the owning educator explicitly approves them (`status='approved'`).
- **Cascading & Restrictive FKs:** User-owned child rows cascade on delete (`CASCADE`), while shared catalog entities (`scenarios`, `industry_configurations`) use `RESTRICT` to prevent accidental orphan deletion.
- **Concurrent Updates:** `SELECT FOR UPDATE` + composite `Idempotency-Key` unique indexes prevent double-deductions and lost updates.

### 6. Database Migrations (`backend/alembic/versions/`)

All **12 linear Alembic revisions** from initial foundation to current head:

| Rev | Revision ID | Summary | Status |
| :--- | :--- | :--- | :--- |
| 1 | `20261212_0001` | Initial 17 core foundation tables | **Implemented and verified** |
| 2 | `20261212_0002` | `auth_sessions` & refresh token family tracking | **Implemented and verified** |
| 3 | `20261212_0003` | Scenario, concept graph, simulation snapshots & decisions | **Implemented and verified** |
| 4 | `20261212_0004` | Marketing Arena tables (`marketing_audiences`, `campaigns`, `campaign_allocations`, `campaign_execution_results`) | **Implemented and verified** |
| 5 | `20261212_0005` | Boardroom Crisis tables (`crisis_events`, `boardroom_reports`, `stakeholder_reports`, `crisis_response_options`, `crisis_responses`) | **Implemented and verified** |
| 6 | `20261212_0006` | AI interactions & learning evaluations schema refinements | **Implemented and verified** |
| 7 | `20261212_0007` | Reflections, missions, frameworks & session results | **Implemented and verified** |
| 8 | `20261212_0008` | Phase 11 concurrency/idempotency indexes & constraints | **Implemented and verified** |
| 9 | `20261213_0009` | Educator classrooms, memberships, assignments & `admin_audit_logs` | **Implemented and verified** |
| 10 | `20261213_0010` | `admin_audit_logs.updated_at` timestamp consistency | **Implemented and verified** |
| 11 | `20261213_0011` | `assignment_submissions` table | **Implemented and verified** |
| 12 | `20261213_0012` **(head)** | Generic multi-industry startup platform (6 new tables + `game_sessions.startup_id`) | **Implemented and verified** |

- **Safe Practices:** Migrations run automatically via the one-shot `ventureverse-migrate` container (`alembic upgrade head`) before backend startup. Destructive downgrades are never executed in production; schema changes follow expand-and-contract patterns.

### 7. Data Access Architecture & Storage Boundary

- **PostgreSQL 18:** Users, profiles, refresh-token hashes, startups, business models, industry configs, sessions, business states, snapshots, decisions, campaigns, crises, AI interactions, evaluations, advisor recommendations, reflections, frameworks, classrooms, assignments, submissions, audit logs.
- **Redis 7:** Transient IP/account rate-limit counters (`auth` and `ai` sliding windows) with automatic TTL expiry.

### 8. Data Retention, Backup & Status Summary

| Capability | Status | Notes |
| :--- | :--- | :--- |
| 40-table PostgreSQL 18 schema + 12 linear Alembic migrations | **Implemented and verified** | Live verified on `ventureverse` & `ventureverse_test` |
| Automated `pg_dump` + SHA-256 + isolated `verify_restore.sh` | **Implemented and verified** | Runs in `ventureverse-backup` container |
| Optional AES-256 encryption & S3 upload in backup script | **Partially implemented** | Script hooks exist; requires external S3 credentials & `awscli` image |
| Automated GDPR/account hard-erasure pipeline | **Planned / not implemented** | Currently uses `users.is_active = False` and startup archiving (`status='archived'`) |
| Multi-node streaming read replicas / Patroni HA | **Planned / not implemented** | Single-node PostgreSQL 18 container with named volume |
