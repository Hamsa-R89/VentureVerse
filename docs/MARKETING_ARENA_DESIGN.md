# VentureVerse — Phase 5: Marketing Arena Design

## 1. Purpose

The **Marketing Arena** enables an authenticated learner acting as QuickBite's marketing manager to plan, validate, edit, and launch a database-backed marketing campaign with a maximum campaign budget of **₹1,00,000.00 (INR)**, and observe its authoritative, deterministic consequences on QuickBite's live business simulation state.

## 2. Database Schema (Alembic Migration `20261212_0004`)

Phase 5 extends the existing `campaigns` and `campaign_allocations` tables and adds three normalized tables (preserving migrations `0001`–`0003` untouched):

| Table | Purpose | Key Constraints |
| :--- | :--- | :--- |
| `marketing_audiences` | Configurable target audience segments (`students`, `working_professionals`, `families`, `corporate_customers`, `general_urban`) | Unique `slug`, positive `estimated_market_size`, `avg_order_value`, `orders_per_customer`, `response_multiplier`; `JSONB` `channel_affinities` |
| `marketing_channels` | Configurable channels (`social_media`, `search_ads`, `influencer`, `referral`, `local_events`, `content_marketing`) | Unique `slug`, positive `cpm_inr`, valid `base_ctr_percent`, `base_conversion_rate_percent`, `reach_ratio`, min/max allocation bounds |
| `campaigns` (extended) | Draft & launched session campaigns | Added `user_id` FK (`CASCADE`), `audience_id` FK (`SET NULL`), `decision_id` FK (`SET NULL`), `launched_at`, and unique `(session_id, launch_idempotency_key)` |
| `campaign_allocations` (extended) | Per-channel budget splits + separated pre-launch estimates and post-launch actuals | Added `'content_marketing'` to channel CHECK, plus `estimated_impressions`, `estimated_clicks`, `estimated_conversions`, `actual_impressions`, `actual_clicks`, `conversion_rate_percent`, `actual_cac`, `actual_revenue` |
| `campaign_execution_results` | 1:1 post-launch authoritative performance record + structured factual Business Intelligence insights | Unique `campaign_id`, FKs to `campaigns`, `game_sessions`, `users`, non-negative metric checks, `insights_json` (`JSONB`) |

## 3. Simulation Integration (Zero Double-Counting)

Launching a campaign executes inside a single atomic database transaction:
1. Validates campaign status (`draft`), session status (`in_progress`), `launch_idempotency_key` uniqueness, ₹1,00,000 budget ceiling, and available business cash.
2. Computes deterministic channel impressions, reach, clicks, conversions (`customers_acquired`), and `campaign_demand` via `app/simulator/marketing_engine.py`.
3. Feeds `marketing_spend`, `external_acquired_customers`, and `external_campaign_demand` into the existing Phase 4 `simulate_turn(...)` engine (`app/simulator/engine.py`).
4. `simulate_turn(...)` adds campaign demand to retained-customer demand (without recomputing marketing acquisition a second time), enforces `min(demand, delivery_capacity, team_capacity)` fulfilment caps, enforces `ending_cash >= 0`, and updates cash balance, revenue, expenses, customer satisfaction, brand reputation, and market share.
5. Persists updated `BusinessState`, incremented `GameSession.current_turn`, a linked `StudentDecision`, a new `BusinessMetricSnapshot`, updated `Campaign` & `CampaignAllocation` actuals, and `CampaignExecutionResult` with factual insights.

## 4. Authenticated API Endpoints (`/api/v1/marketing`)

- `GET /api/v1/marketing/audiences` — Available target audiences.
- `GET /api/v1/marketing/channels` — Available marketing channels.
- `POST /api/v1/marketing/sessions/{session_id}/campaigns/validate-budget` — Validate ₹1,00,000 rules & available cash and preview deterministic estimates.
- `POST /api/v1/marketing/sessions/{session_id}/campaigns` — Create draft campaign.
- `GET /api/v1/marketing/sessions/{session_id}/campaigns` — List campaigns for owned session.
- `GET /api/v1/marketing/sessions/{session_id}/history` — Execution history of launched campaigns for owned session.
- `GET /api/v1/marketing/campaigns/{campaign_id}` — Campaign detail (owner only).
- `PATCH /api/v1/marketing/campaigns/{campaign_id}` — Edit draft campaign (owner only).
- `POST /api/v1/marketing/campaigns/{campaign_id}/launch` — Launch campaign atomically (idempotency-protected).
- `GET /api/v1/marketing/campaigns/{campaign_id}/performance` — Post-launch performance & Business Intelligence insights.
- `GET /api/v1/marketing/campaigns/{campaign_id}/channels` — Channel-level estimated vs actual outcomes.
