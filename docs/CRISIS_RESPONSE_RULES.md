# VentureVerse — Crisis Response & Consequence Rules

## 1. Validation & Guardrails

- **Financial Validation**: `option.estimated_cost <= business_state.cash_balance` and projected `ending_cash >= ₹0.00`. Unaffordable options raise `400 insufficient_funds` with zero DB mutation.
- **Idempotency**: Duplicate `Idempotency-Key` / `idempotency_key` submissions or responses to already `resolved`/`mitigated` crises return `409 Conflict`.
- **No Double-Counting**: Applying a crisis response updates `BusinessState`, records a `StudentDecision` (`decision_type="crisis_response"`), updates the latest `BusinessMetricSnapshot` cash/reputation/retention fields, and persists `CrisisResponse` in a single atomic transaction.

## 2. Non-Automatic Success Outcomes

Each crisis presents 3 distinct strategies with documented `Decimal` costs and deterministic outcomes:
- **Targeted Investment / Restructuring (`resolved`)**: Higher upfront cost, resolves the crisis, restores key KPIs (e.g., `OPS_EXPAND_FLEET`: `₹30,000` → `+120` delivery capacity, `+6.00` satisfaction, `+3.00` reputation).
- **Moderate Mitigation (`mitigated`)**: Moderate cost, stabilizes the situation with partial KPI recovery (e.g., `OPS_THROTTLE_DEMAND`: `₹10,000` → `+40` delivery capacity, `+2.00` satisfaction, `-1.00` reputation).
- **Risky Deferral / Status Quo (`escalated`)**: `₹0.00` upfront cost, **escalates** the crisis and penalizes customer satisfaction, brand reputation, or team morale (e.g., `OPS_DEFER_EXPANSION` → `-8.00` satisfaction, `-6.00` reputation, `-5.00` morale).
