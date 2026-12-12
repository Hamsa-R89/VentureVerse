# VentureVerse — Deterministic Business Simulation Rules

## 1. Design Guarantees

- **100% Deterministic:** Identical `(state, decision, config)` inputs always produce bit-for-bit identical outputs. No random numbers or AI-hallucinated KPIs are used.
- **Exact `Decimal` Arithmetic:** All monetary amounts, rates, and percentages use Python `Decimal` quantized to `0.01` with `ROUND_HALF_UP`. Zero `float` arithmetic.
- **No Negative Cash:** `allow_negative_cash = False` is enforced both pre-simulation (upfront discretionary spend ≤ cash balance) and post-simulation (projected ending cash ≥ `₹0.00`). Rejected decisions leave the database completely unchanged.
- **Idempotency:** `student_decisions` enforces a unique constraint on `(session_id, idempotency_key)` (accepted via request body `idempotency_key` or `Idempotency-Key` header), returning `409 Conflict` on duplicate submissions.

## 2. Validated Decision Inputs

| Field | Bounds | Default |
| :--- | :--- | :--- |
| `marketing_spend` | `>= ₹0.00` | `₹0.00` |
| `delivery_capacity_investment` | `>= ₹0.00` | `₹0.00` |
| `team_investment` | `>= ₹0.00` | `₹0.00` |
| `tech_investment` | `>= ₹0.00` | `₹0.00` |
| `price_per_order` | `₹150.00` – `₹800.00` | `₹320.00` |
| `discount_percent` | `0.00%` – `40.00%` | `0.00%` |

## 3. Turn Formulas (`app/simulator/engine.py`)

1. **Capacity Expansion**
   - `delivery_capacity' = delivery_capacity + floor(delivery_capacity_investment / 250)`
   - `team_capacity' = team_capacity + floor(team_investment / 300)`
   - `effective_capacity = min(delivery_capacity', team_capacity')`
   - `tech_efficiency' = clamp(tech_efficiency + tech_investment / 2500, 0, 100)`

2. **Customer Acquisition & Retention**
   - `effective_cac = max(120, 220 - (satisfaction - 50) * 1.0 - discount_percent * 1.5)`
   - `acquired_customers = floor(marketing_spend / effective_cac)` (0 if `marketing_spend == 0`)
   - `retained_customers = round(active_customers * retention_rate / 100)`
   - `active_customers' = retained_customers + acquired_customers`

3. **Demand & Fulfilment**
   - `price_factor = max(0.50, 1.00 + (320 - price_per_order) / 640 + (discount_percent / 100) * 0.60)`
   - `demand_orders = round(active_customers' * 2.20 * price_factor)`
   - `orders_fulfilled = min(demand_orders, effective_capacity)`
   - `unfulfilled_orders = max(0, demand_orders - orders_fulfilled)`
   - `fulfilment_rate = (orders_fulfilled / demand_orders) * 100` (100% if `demand_orders == 0`)
   - `delivery_performance = clamp(fulfilment_rate * 0.75 + tech_efficiency' * 0.25, 0, 100)`

4. **Revenue, Operating Costs, Profit & Cash Flow**
   - `net_aov = price_per_order * (1 - discount_percent / 100)`
   - `turn_revenue = orders_fulfilled * (net_aov * 0.22 + 25.00)`
   - `var_cost_per_order = max(24.00, 38.00 - max(0, (tech_efficiency' - 50) * 0.20))`
   - `operating_expenses = 65000.00 + orders_fulfilled * var_cost_per_order`
   - `total_expenses = operating_expenses + discretionary_spend`
   - `net_profit = turn_revenue - total_expenses`
   - `ending_cash = starting_cash + net_profit` (rejected if `< 0.00`)
   - `marketing_roi = ((turn_revenue - marketing_spend) / marketing_spend) * 100` (0 if `marketing_spend == 0`)

5. **Satisfaction, Retention, Brand Reputation, Team Morale & Market Share**
   - `sat_delta = +3.00` if `fulfilment_rate >= 95%`, else `-0.35 * (100 - fulfilment_rate)`
   - `+2.00` additional satisfaction bonus if `tech_investment >= 10000`
   - `retention_rate' = clamp(35.00 + satisfaction' * 0.55, 20.00, 95.00)`
   - `brand_reputation' = clamp(brand_reputation + (satisfaction' - 65.00) * 0.15, 0, 100)`
   - `team_morale' = clamp(team_morale + (+4 if team_investment >= 10000) + (-5 if team_utilization >= 95%), 0, 100)`
   - `market_share' = clamp((orders_fulfilled / 15000) * 100, 0, 100)`
