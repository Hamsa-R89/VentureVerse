# VentureVerse — Boardroom Crisis Architecture & Design

## 1. Database Schema (Alembic Migration `20261212_0005`)

Phase 6 preserves all prior migrations (`0001`–`0004`) and adds three normalized tables while extending `crisis_events` and `stakeholder_reports`:
- `crisis_events` (extended): Added `user_id`, `category`, `trigger_metrics` (`JSONB`), `contributing_decision_ids` (`JSONB`).
- `stakeholder_reports` (extended): Extended role CHECK constraint to include `cfo`, `coo`, `cmo`, `hr_lead`, `tech_lead`.
- `boardroom_reports`: 1:1 with `crisis_events`, separating factual snapshots (`triggering_conditions`, `financial_metrics`, `operational_metrics`, `customer_impact`, `department_impact`, `contributing_decisions`) from `business_risks`.
- `crisis_response_options`: 3 crisis-specific strategies per triggered crisis (`estimated_cost`, `expected_effects`, `risk_level`, `resolution_outcome`).
- `crisis_responses`: 1:1 with responded `crisis_events`, storing `reasoning`, `cost_incurred`, `outcome_status`, `state_before`, `state_after`, `consequences_json`, `decision_id`, and unique `(session_id, idempotency_key)`.

## 2. Five Structured Stakeholder Perspectives (Not AI Agents)

Every triggered crisis generates 5 persisted, data-grounded executive perspectives in `stakeholder_reports`:
1. **CFO (`cfo`)** — Cash balance, burn rate, runway turns, zero-overdraft risk.
2. **COO (`coo`)** — Delivery capacity, demand, fulfilled vs unfulfilled orders, delivery performance.
3. **CMO (`cmo`)** — Active customers, CAC, brand reputation, retention.
4. **VP People & HR (`hr_lead`)** — Team capacity, team utilization %, team morale & burnout risk.
5. **CTO / Technology Lead (`tech_lead`)** — Tech efficiency score, delivery performance, dispatch reliability.

These remain structured business perspectives, strictly separate from the planned Phase 7+ specialized AI learning agents.

## 3. Authenticated API Endpoints (`/api/v1/crises`)

- `POST /api/v1/crises/sessions/{session_id}/detect`
- `GET /api/v1/crises/sessions/{session_id}/active`
- `GET /api/v1/crises/sessions/{session_id}/history`
- `GET /api/v1/crises/{crisis_id}`
- `GET /api/v1/crises/{crisis_id}/report`
- `GET /api/v1/crises/{crisis_id}/stakeholders`
- `GET /api/v1/crises/{crisis_id}/options`
- `POST /api/v1/crises/{crisis_id}/respond`
- `GET /api/v1/crises/{crisis_id}/consequences`
- `GET /api/v1/crises/{crisis_id}/status`
