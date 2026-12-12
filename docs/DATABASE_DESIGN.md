# VentureVerse — Database Design Document

## 1. Purpose & Scope

This document defines the normalized PostgreSQL database schema for **VentureVerse**, an AI-powered business simulation and experiential learning platform. The schema is designed for **Supabase PostgreSQL** in hosted environments and standard **PostgreSQL 15+** for local development.

The initial scenario is **QuickBite** (a food-delivery startup in Bengaluru with an initial capital of ₹5,00,000), while the schema is generalized so additional business scenarios can be added as data without schema redesign.

## 2. Design Principles

1. **PostgreSQL-First Normalization (3NF)**: Every entity has a single clear responsibility, explicit foreign keys, unique constraints, and check constraints.
2. **Exact Financial Arithmetic**: All monetary values use `NUMERIC(14, 2)` (mapped to Python `Decimal`). Floating-point types (`FLOAT`, `DOUBLE PRECISION`) are strictly prohibited for financial amounts. Percentages, rates, and scores use `NUMERIC(5, 2)` or `NUMERIC(6, 4)`.
3. **UUID Primary Keys**: All tables use `UUID` primary keys (`uuid.uuid4`), avoiding enumerable integer IDs and aligning with Supabase conventions.
4. **Timezone-Aware Audit Timestamps**: Every table includes `created_at` and `updated_at` (`TIMESTAMPTZ`, default `NOW()`).
5. **Flexible Domain Enums via `CHECK` Constraints**: Status and category fields use `VARCHAR` with explicit `CHECK` constraints rather than PostgreSQL `ENUM` types, ensuring strict validation while keeping future Alembic migrations non-blocking.
6. **Extensible Structured Payloads (`JSONB`)**: Scenario configuration, decision payloads, evaluation rubrics, and agent context snapshots use PostgreSQL `JSONB` for structured extensibility without sacrificing relational integrity on core columns.
7. **Learner Data Isolation**: Every learner's gameplay state is anchored to `game_sessions.user_id`. AI interactions, evaluations, and results also store `user_id` alongside `session_id` for fast ownership checks and analytics. No unnecessary multi-tenant SaaS hierarchy is introduced.
8. **Historical Retention**: Snapshots, decisions, campaigns, crises, agent interactions, and evaluations are append-oriented and preserved for replay and longitudinal learning analytics.

## 3. Naming Conventions

All constraints follow a deterministic SQLAlchemy metadata naming convention for clean Alembic migrations:

| Constraint Type | Pattern | Example |
| :--- | :--- | :--- |
| Primary Key | `pk_<table>` | `pk_game_sessions` |
| Foreign Key | `fk_<table>_<column>_<ref_table>` | `fk_game_sessions_user_id_users` |
| Unique | `uq_<table>_<column>` | `uq_users_email` |
| Check | `ck_<table>_<name>` | `ck_campaigns_budget_non_negative` |
| Index | `ix_<table>_<column>` | `ix_game_sessions_user_id` |

---

## 4. Entity Inventory (17 Tables)

### Domain A: Learner Management

#### 1. `users`
Core authentication and identity record for learners and administrators.

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | Generated UUIDv4 |
| `email` | `VARCHAR(255)` | NO | UNIQUE, INDEX | Lowercased email address |
| `password_hash` | `VARCHAR(255)` | NO | | Hashed password (bcrypt/argon2 in Phase 2) |
| `full_name` | `VARCHAR(150)` | NO | | Display name |
| `role` | `VARCHAR(30)` | NO | DEFAULT `'learner'`, CHECK (`'learner'`, `'educator'`, `'admin'`) | Access role |
| `is_active` | `BOOLEAN` | NO | DEFAULT `true` | Account status |
| `is_verified` | `BOOLEAN` | NO | DEFAULT `false` | Email verification status |
| `last_login_at` | `TIMESTAMPTZ` | YES | | Last successful login |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | Audit timestamp |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | Audit timestamp |

#### 2. `learner_profiles`
Extended educational background, learning preferences, and aggregate progress for a learner (1:1 with `users`).

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `user_id` | `UUID` | NO | FK → `users.id` (`CASCADE`), UNIQUE, INDEX | 1:1 link to user |
| `institution` | `VARCHAR(200)` | YES | | College, university, or cohort |
| `academic_level` | `VARCHAR(50)` | YES | | e.g., `'undergraduate'`, `'mba'`, `'founder'` |
| `experience_level` | `VARCHAR(30)` | NO | DEFAULT `'beginner'`, CHECK (`'beginner'`, `'intermediate'`, `'advanced'`) | Business familiarity |
| `learning_goals` | `TEXT` | YES | | Learner-stated objectives |
| `preferred_language` | `VARCHAR(20)` | NO | DEFAULT `'en'` | UI/tutor language code |
| `total_sessions_completed` | `INTEGER` | NO | DEFAULT `0`, CHECK (`>= 0`) | Cached summary counter |
| `highest_score` | `NUMERIC(5, 2)` | YES | CHECK (`>= 0 AND <= 100`) | Best overall session score |
| `metadata_json` | `JSONB` | NO | DEFAULT `{}` | Additional profile preferences |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

---

### Domain B: Scenario & Learning Content

#### 3. `scenarios`
Reusable business simulation scenarios (e.g., QuickBite Bengaluru). Multiple learners can run independent sessions of the same scenario.

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `slug` | `VARCHAR(100)` | NO | UNIQUE, INDEX | e.g., `'quickbite-bengaluru'` |
| `title` | `VARCHAR(200)` | NO | | e.g., `'QuickBite: Food Delivery in Bengaluru'` |
| `subtitle` | `VARCHAR(300)` | YES | | Short hook |
| `description` | `TEXT` | NO | | Detailed scenario narrative |
| `industry` | `VARCHAR(100)` | NO | | e.g., `'Food Delivery & Quick Commerce'` |
| `city` | `VARCHAR(100)` | NO | | e.g., `'Bengaluru'` |
| `currency_code` | `VARCHAR(3)` | NO | DEFAULT `'INR'` | ISO 4217 code |
| `initial_capital` | `NUMERIC(14, 2)` | NO | CHECK (`> 0`) | e.g., `500000.00` (₹5,00,000) |
| `total_turns` | `INTEGER` | NO | DEFAULT `12`, CHECK (`> 0`) | Total simulation periods (weeks/months) |
| `difficulty_level` | `VARCHAR(30)` | NO | DEFAULT `'standard'`, CHECK (`'beginner'`, `'standard'`, `'advanced'`) | |
| `is_active` | `BOOLEAN` | NO | DEFAULT `true`, INDEX | Published flag |
| `initial_state_config` | `JSONB` | NO | DEFAULT `{}` | Baseline simulation parameters |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

#### 4. `business_concepts`
Core business concepts taught through VentureVerse (e.g., CAC, LTV, Burn Rate, Unit Economics, Market Positioning). Can be global (`scenario_id IS NULL`) or scenario-specific.

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `scenario_id` | `UUID` | YES | FK → `scenarios.id` (`SET NULL`), INDEX | Nullable for reusable cross-scenario concepts |
| `slug` | `VARCHAR(100)` | NO | UNIQUE, INDEX | e.g., `'customer-acquisition-cost'` |
| `name` | `VARCHAR(150)` | NO | | Concept display name |
| `category` | `VARCHAR(80)` | NO | INDEX | e.g., `'marketing'`, `'finance'`, `'operations'`, `'strategy'` |
| `summary` | `TEXT` | NO | | Concise definition |
| `detailed_explanation` | `TEXT` | YES | | Deep-dive learning material |
| `formula_expression` | `VARCHAR(255)` | YES | | Optional formula (e.g., `Marketing Spend / New Customers`) |
| `difficulty_level` | `VARCHAR(30)` | NO | DEFAULT `'foundational'`, CHECK (`'foundational'`, `'intermediate'`, `'advanced'`) | |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

#### 5. `concept_relationships`
Directed graph edges representing how business concepts connect (e.g., `CAC` *impacts* `Unit Economics`, `Retention Rate` *drives* `LTV`).

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `source_concept_id` | `UUID` | NO | FK → `business_concepts.id` (`CASCADE`), INDEX | Origin concept |
| `target_concept_id` | `UUID` | NO | FK → `business_concepts.id` (`CASCADE`), INDEX | Destination concept |
| `relationship_type` | `VARCHAR(50)` | NO | CHECK (`'prerequisite'`, `'impacts'`, `'tradeoff'`, `'reinforces'`, `'component_of'`, `'contrasts_with'`) | Edge semantics |
| `strength` | `NUMERIC(3, 2)` | NO | DEFAULT `1.00`, CHECK (`> 0 AND <= 1`) | Relative link strength |
| `explanation` | `TEXT` | YES | | Why these concepts connect |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

- **Unique Constraint**: `(source_concept_id, target_concept_id, relationship_type)`
- **Check Constraint**: `source_concept_id <> target_concept_id` (prevents self-loops)

#### 6. `missions`
Structured stages/objectives within a scenario (e.g., Launch Positioning, Marketing Arena Sprint, Boardroom Crisis Response).

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `scenario_id` | `UUID` | NO | FK → `scenarios.id` (`CASCADE`), INDEX | Owning scenario |
| `primary_concept_id` | `UUID` | YES | FK → `business_concepts.id` (`SET NULL`), INDEX | Key concept tested |
| `code` | `VARCHAR(60)` | NO | | e.g., `'M1_LAUNCH'`, `'M2_MARKETING_ARENA'` |
| `title` | `VARCHAR(200)` | NO | | Mission title |
| `description` | `TEXT` | NO | | Brief shown to learner |
| `mission_type` | `VARCHAR(40)` | NO | CHECK (`'concept_discovery'`, `'marketing_arena'`, `'operations'`, `'boardroom_crisis'`, `'strategy_review'`) | Phase category |
| `sequence_order` | `INTEGER` | NO | CHECK (`>= 1`) | Ordering within scenario |
| `target_turn` | `INTEGER` | NO | DEFAULT `1`, CHECK (`>= 1`) | Simulation turn when mission activates |
| `objectives_json` | `JSONB` | NO | DEFAULT `{}` | Structured win/completion criteria |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

- **Unique Constraints**: `(scenario_id, code)` and `(scenario_id, sequence_order)`

---

### Domain C: Game Sessions & Business State

#### 7. `game_sessions`
A learner's individual playthrough of a scenario. One learner can have many sessions (replays, multiple scenarios).

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `user_id` | `UUID` | NO | FK → `users.id` (`CASCADE`), INDEX | Owning learner |
| `scenario_id` | `UUID` | NO | FK → `scenarios.id` (`RESTRICT`), INDEX | Scenario being played |
| `current_mission_id` | `UUID` | YES | FK → `missions.id` (`SET NULL`) | Active mission pointer |
| `session_number` | `INTEGER` | NO | DEFAULT `1`, CHECK (`>= 1`) | Attempt number for this learner + scenario |
| `status` | `VARCHAR(30)` | NO | DEFAULT `'in_progress'`, INDEX, CHECK (`'in_progress'`, `'paused'`, `'completed'`, `'abandoned'`, `'bankrupt'`) | Lifecycle state |
| `current_turn` | `INTEGER` | NO | DEFAULT `1`, CHECK (`>= 1`) | Current simulation turn |
| `started_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | Session start time |
| `completed_at` | `TIMESTAMPTZ` | YES | | Session completion time |
| `settings_snapshot` | `JSONB` | NO | DEFAULT `{}` | Frozen scenario config at session start |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

- **Composite Index**: `(user_id, scenario_id, status)` for fast learner dashboard queries.

#### 8. `business_states`
Current mutable operational and financial state of the startup for a given `game_sessions` row (1:1 with `game_sessions`).

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `session_id` | `UUID` | NO | FK → `game_sessions.id` (`CASCADE`), UNIQUE, INDEX | 1:1 with session |
| `turn_number` | `INTEGER` | NO | DEFAULT `1`, CHECK (`>= 1`) | Last simulated turn |
| `cash_balance` | `NUMERIC(14, 2)` | NO | | Current cash (₹); may drop below 0 on bankruptcy |
| `cumulative_revenue` | `NUMERIC(14, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0`) | Total revenue to date |
| `cumulative_expenses` | `NUMERIC(14, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0`) | Total expenses to date |
| `monthly_burn_rate` | `NUMERIC(14, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0`) | Current burn rate |
| `active_customers` | `INTEGER` | NO | DEFAULT `0`, CHECK (`>= 0`) | Active customer base |
| `total_orders` | `INTEGER` | NO | DEFAULT `0`, CHECK (`>= 0`) | Cumulative orders fulfilled |
| `average_order_value` | `NUMERIC(10, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0`) | Average order value (₹) |
| `customer_acquisition_cost` | `NUMERIC(10, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0`) | Blended CAC (₹) |
| `customer_retention_rate` | `NUMERIC(5, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0 AND <= 100`) | Percentage (0–100) |
| `brand_reputation` | `NUMERIC(5, 2)` | NO | DEFAULT `50.00`, CHECK (`>= 0 AND <= 100`) | Reputation index (0–100) |
| `market_share` | `NUMERIC(5, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0 AND <= 100`) | Market share % |
| `operational_capacity` | `INTEGER` | NO | DEFAULT `100`, CHECK (`>= 0`) | Delivery/order capacity |
| `team_morale` | `NUMERIC(5, 2)` | NO | DEFAULT `75.00`, CHECK (`>= 0 AND <= 100`) | Morale score (0–100) |
| `extra_metrics` | `JSONB` | NO | DEFAULT `{}` | Scenario-specific KPIs |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

#### 9. `business_metric_snapshots`
Immutable time-series history of startup metrics at each simulation turn for charts, replay, and learning analytics.

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `session_id` | `UUID` | NO | FK → `game_sessions.id` (`CASCADE`), INDEX | Owning session |
| `turn_number` | `INTEGER` | NO | CHECK (`>= 0`) | Turn 0 = initial baseline |
| `cash_balance` | `NUMERIC(14, 2)` | NO | | Cash at end of turn |
| `period_revenue` | `NUMERIC(14, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0`) | Revenue earned in this turn |
| `period_expenses` | `NUMERIC(14, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0`) | Expenses incurred in this turn |
| `net_profit` | `NUMERIC(14, 2)` | NO | DEFAULT `0.00` | Revenue − Expenses |
| `active_customers` | `INTEGER` | NO | DEFAULT `0`, CHECK (`>= 0`) | |
| `orders_fulfilled` | `INTEGER` | NO | DEFAULT `0`, CHECK (`>= 0`) | |
| `customer_acquisition_cost` | `NUMERIC(10, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0`) | |
| `customer_retention_rate` | `NUMERIC(5, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0 AND <= 100`) | |
| `brand_reputation` | `NUMERIC(5, 2)` | NO | DEFAULT `50.00`, CHECK (`>= 0 AND <= 100`) | |
| `market_share` | `NUMERIC(5, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0 AND <= 100`) | |
| `metrics_payload` | `JSONB` | NO | DEFAULT `{}` | Full turn simulation breakdown |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

- **Unique Constraint**: `(session_id, turn_number)`

---

### Domain D: Marketing Arena

#### 10. `campaigns`
Marketing campaigns created by a learner within a specific `game_sessions` playthrough.

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `session_id` | `UUID` | NO | FK → `game_sessions.id` (`CASCADE`), INDEX | Owning session |
| `mission_id` | `UUID` | YES | FK → `missions.id` (`SET NULL`), INDEX | Associated mission |
| `name` | `VARCHAR(150)` | NO | | Campaign name |
| `objective` | `VARCHAR(60)` | NO | CHECK (`'awareness'`, `'acquisition'`, `'retention'`, `'reactivation'`, `'crisis_recovery'`) | Strategic goal |
| `target_segment` | `VARCHAR(100)` | NO | | e.g., `'tech_park_professionals'`, `'college_students'` |
| `total_budget` | `NUMERIC(14, 2)` | NO | CHECK (`> 0`) | Allocated budget (₹) |
| `spent_budget` | `NUMERIC(14, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0`) | Budget consumed |
| `start_turn` | `INTEGER` | NO | CHECK (`>= 1`) | Activation turn |
| `end_turn` | `INTEGER` | YES | | Optional end turn (`end_turn >= start_turn` when set) |
| `status` | `VARCHAR(30)` | NO | DEFAULT `'draft'`, INDEX, CHECK (`'draft'`, `'active'`, `'paused'`, `'completed'`, `'cancelled'`) | |
| `performance_summary` | `JSONB` | NO | DEFAULT `{}` | Simulated ROI, impressions, conversions |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

- **Check Constraints**: `spent_budget <= total_budget`, `end_turn IS NULL OR end_turn >= start_turn`

#### 11. `campaign_allocations`
Channel-level budget splits and performance outcomes within a `campaigns` row.

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `campaign_id` | `UUID` | NO | FK → `campaigns.id` (`CASCADE`), INDEX | Parent campaign |
| `channel` | `VARCHAR(60)` | NO | CHECK (`'social_media'`, `'search_ads'`, `'influencer'`, `'referral'`, `'local_events'`, `'discount_coupons'`, `'pr_media'`) | Marketing channel |
| `allocated_amount` | `NUMERIC(14, 2)` | NO | CHECK (`>= 0`) | Budget in currency (₹) |
| `allocation_percentage` | `NUMERIC(5, 2)` | NO | CHECK (`>= 0 AND <= 100`) | Share of campaign budget |
| `estimated_reach` | `INTEGER` | NO | DEFAULT `0`, CHECK (`>= 0`) | Projected audience |
| `actual_conversions` | `INTEGER` | NO | DEFAULT `0`, CHECK (`>= 0`) | Simulated conversions |
| `actual_roi` | `NUMERIC(8, 2)` | YES | | Simulated ROI percentage |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

- **Unique Constraint**: `(campaign_id, channel)`

---

### Domain E: Decisions & Boardroom Crisis

#### 12. `crisis_events`
Session-scoped Boardroom Crisis incidents (e.g., delivery partner strike, viral food-safety complaint, competitor flash discounting).

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `session_id` | `UUID` | NO | FK → `game_sessions.id` (`CASCADE`), INDEX | Owning session |
| `mission_id` | `UUID` | YES | FK → `missions.id` (`SET NULL`) | Associated mission |
| `crisis_code` | `VARCHAR(60)` | NO | | e.g., `'CRISIS_RIDER_STRIKE'` |
| `title` | `VARCHAR(200)` | NO | | Crisis headline |
| `description` | `TEXT` | NO | | Situation briefing |
| `severity` | `VARCHAR(20)` | NO | CHECK (`'low'`, `'medium'`, `'high'`, `'critical'`) | Impact tier |
| `triggered_turn` | `INTEGER` | NO | CHECK (`>= 1`) | Turn triggered |
| `resolved_turn` | `INTEGER` | YES | | Turn resolved (`>= triggered_turn` when set) |
| `status` | `VARCHAR(30)` | NO | DEFAULT `'active'`, INDEX, CHECK (`'active'`, `'mitigated'`, `'resolved'`, `'escalated'`, `'expired'`) | |
| `impact_summary` | `JSONB` | NO | DEFAULT `{}` | Structured KPI deltas |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

#### 13. `student_decisions`
Every strategic, operational, marketing, or crisis decision submitted by a learner during a session.

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `session_id` | `UUID` | NO | FK → `game_sessions.id` (`CASCADE`), INDEX | Owning session |
| `user_id` | `UUID` | NO | FK → `users.id` (`CASCADE`), INDEX | Decision maker |
| `mission_id` | `UUID` | YES | FK → `missions.id` (`SET NULL`), INDEX | Mission context |
| `crisis_event_id` | `UUID` | YES | FK → `crisis_events.id` (`SET NULL`), INDEX | Crisis context if responding to crisis |
| `turn_number` | `INTEGER` | NO | CHECK (`>= 1`) | Simulation turn |
| `decision_type` | `VARCHAR(50)` | NO | INDEX, CHECK (`'pricing'`, `'marketing'`, `'operations'`, `'hiring'`, `'funding'`, `'crisis_response'`, `'product'`, `'strategy'`) | Domain category |
| `summary` | `VARCHAR(300)` | NO | | Short summary of choice |
| `rationale` | `TEXT` | YES | | Learner's written reasoning |
| `financial_impact` | `NUMERIC(14, 2)` | NO | DEFAULT `0.00` | Immediate cash impact (₹) |
| `decision_payload` | `JSONB` | NO | DEFAULT `{}` | Structured parameters submitted |
| `outcome_payload` | `JSONB` | NO | DEFAULT `{}` | Deterministic simulator output |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

- **Composite Index**: `(session_id, turn_number)`

#### 14. `stakeholder_reports`
Boardroom memos, investor updates, customer sentiment briefs, or operations alerts delivered to the learner within a session.

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `session_id` | `UUID` | NO | FK → `game_sessions.id` (`CASCADE`), INDEX | Owning session |
| `crisis_event_id` | `UUID` | YES | FK → `crisis_events.id` (`SET NULL`), INDEX | Optional crisis link |
| `turn_number` | `INTEGER` | NO | CHECK (`>= 1`) | Turn issued |
| `stakeholder_role` | `VARCHAR(60)` | NO | CHECK (`'investor'`, `'co_founder'`, `'operations_lead'`, `'marketing_lead'`, `'customer_voice'`, `'board_member'`, `'regulator'`) | Sender persona |
| `stakeholder_name` | `VARCHAR(120)` | NO | | Persona name |
| `title` | `VARCHAR(200)` | NO | | Report headline |
| `content` | `TEXT` | NO | | Full report text |
| `sentiment` | `VARCHAR(20)` | NO | DEFAULT `'neutral'`, CHECK (`'positive'`, `'neutral'`, `'concerned'`, `'critical'`) | Tone indicator |
| `is_read` | `BOOLEAN` | NO | DEFAULT `false` | Read status |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

---

### Domain F: AI Agents & Learning Analytics

#### 15. `agent_interactions`
Full audit log of interactions between the learner and VentureVerse's specialized AI agents / central orchestrator.

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `session_id` | `UUID` | NO | FK → `game_sessions.id` (`CASCADE`), INDEX | Owning session |
| `user_id` | `UUID` | NO | FK → `users.id` (`CASCADE`), INDEX | Learner |
| `mission_id` | `UUID` | YES | FK → `missions.id` (`SET NULL`) | Active mission |
| `turn_number` | `INTEGER` | NO | DEFAULT `1`, CHECK (`>= 1`) | Turn of interaction |
| `agent_type` | `VARCHAR(50)` | NO | INDEX, CHECK (`'orchestrator'`, `'mentor'`, `'market_analyst'`, `'boardroom_challenger'`, `'evaluator'`) | Specialized agent |
| `interaction_type` | `VARCHAR(40)` | NO | DEFAULT `'chat'`, CHECK (`'chat'`, `'hint'`, `'feedback'`, `'crisis_briefing'`, `'debrief'`) | Interaction mode |
| `user_prompt` | `TEXT` | NO | | Learner input or system trigger |
| `agent_response` | `TEXT` | NO | | Generated agent response |
| `context_snapshot` | `JSONB` | NO | DEFAULT `{}` | State passed to agent |
| `tokens_used` | `INTEGER` | YES | CHECK (`>= 0`) | Token telemetry |
| `latency_ms` | `INTEGER` | YES | CHECK (`>= 0`) | Response latency |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

- **Composite Index**: `(session_id, agent_type, created_at)`

#### 16. `learning_evaluations`
Structured rubric evaluations of learner decisions, concept mastery, and reasoning quality.

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `session_id` | `UUID` | NO | FK → `game_sessions.id` (`CASCADE`), INDEX | Owning session |
| `user_id` | `UUID` | NO | FK → `users.id` (`CASCADE`), INDEX | Evaluated learner |
| `decision_id` | `UUID` | YES | FK → `student_decisions.id` (`SET NULL`), INDEX | Optional specific decision |
| `concept_id` | `UUID` | YES | FK → `business_concepts.id` (`SET NULL`), INDEX | Concept evaluated |
| `evaluation_scope` | `VARCHAR(40)` | NO | CHECK (`'decision'`, `'mission'`, `'concept'`, `'crisis'`, `'session_final'`) | Granularity |
| `score` | `NUMERIC(5, 2)` | NO | CHECK (`>= 0 AND <= 100`) | Numeric score (0–100) |
| `mastery_level` | `VARCHAR(30)` | NO | CHECK (`'novice'`, `'developing'`, `'proficient'`, `'mastery'`) | Mastery band |
| `strengths` | `TEXT` | YES | | What the learner did well |
| `improvements` | `TEXT` | YES | | Actionable growth areas |
| `rubric_breakdown` | `JSONB` | NO | DEFAULT `{}` | Criterion-level scores |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

#### 17. `session_results`
Final consolidated outcome and replay summary for a completed (or ended) `game_sessions` run (1:1 with `game_sessions`).

| Column | Type | Null | Constraints / Default | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | PK | |
| `session_id` | `UUID` | NO | FK → `game_sessions.id` (`CASCADE`), UNIQUE, INDEX | 1:1 with session |
| `user_id` | `UUID` | NO | FK → `users.id` (`CASCADE`), INDEX | Learner |
| `scenario_id` | `UUID` | NO | FK → `scenarios.id` (`RESTRICT`), INDEX | Scenario played |
| `final_cash_balance` | `NUMERIC(14, 2)` | NO | | Ending cash (₹) |
| `total_revenue` | `NUMERIC(14, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0`) | Total revenue earned |
| `total_profit` | `NUMERIC(14, 2)` | NO | DEFAULT `0.00` | Net profit/loss |
| `final_market_share` | `NUMERIC(5, 2)` | NO | DEFAULT `0.00`, CHECK (`>= 0 AND <= 100`) | Ending market share % |
| `overall_score` | `NUMERIC(5, 2)` | NO | CHECK (`>= 0 AND <= 100`) | Composite simulation + learning score |
| `financial_score` | `NUMERIC(5, 2)` | NO | CHECK (`>= 0 AND <= 100`) | Financial discipline score |
| `marketing_score` | `NUMERIC(5, 2)` | NO | CHECK (`>= 0 AND <= 100`) | Marketing strategy score |
| `crisis_score` | `NUMERIC(5, 2)` | NO | CHECK (`>= 0 AND <= 100`) | Crisis leadership score |
| `learning_mastery_score` | `NUMERIC(5, 2)` | NO | CHECK (`>= 0 AND <= 100`) | Concept mastery score |
| `outcome_status` | `VARCHAR(30)` | NO | CHECK (`'thriving'`, `'sustainable'`, `'struggling'`, `'bankrupt'`, `'incomplete'`) | Final startup verdict |
| `executive_summary` | `TEXT` | YES | | AI/system final debrief |
| `highlights_json` | `JSONB` | NO | DEFAULT `{}` | Key turning points for replay |
| `created_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | DEFAULT `NOW()` | |

---

## 5. Multi-Scenario Extensibility

Adding a future scenario (e.g., an EV fleet startup in Pune or a D2C skincare brand in Mumbai) requires **zero schema changes**:
1. Insert a new row in `scenarios` with its `slug`, `currency_code`, `initial_capital`, `total_turns`, and `initial_state_config`.
2. Reuse existing global `business_concepts` (`scenario_id IS NULL`) or add scenario-specific concepts and `concept_relationships`.
3. Define ordered `missions` for the new `scenario_id`.
4. Learners start new `game_sessions` referencing the new `scenario_id`, with all state, decisions, campaigns, crises, and evaluations cleanly isolated per session.
