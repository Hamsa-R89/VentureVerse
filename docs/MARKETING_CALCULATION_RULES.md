# VentureVerse — Marketing Arena Calculation Rules

All Marketing Arena calculations in `app/simulator/marketing_engine.py` are **100% deterministic** and use exact Python `Decimal` arithmetic (`ROUND_HALF_UP`, 2 decimal places). Zero randomness and zero floating-point arithmetic are used.

## 1. Budget Validation Rules

- Maximum campaign budget: `₹1,00,000.00` (`MAX_CAMPAIGN_BUDGET_INR`).
- Every channel allocation must be strictly `> ₹0.00` and within `[channel.min_allocation_inr, channel.max_allocation_inr]`.
- Duplicate channels within a campaign are rejected.
- Sum of channel allocations must be `<= campaign.total_budget <= ₹1,00,000.00`.
- At launch, sum of allocations must be `<= business_state.cash_balance`, and post-simulation `ending_cash` must be `>= ₹0.00`.
- User allocations are never silently modified; invalid plans return explicit validation errors.

## 2. Channel & Audience Formulas

For each allocated channel `c` with spend `A_c` targeting audience `u` under objective `o`:

1. **Objective Modifiers `(ctr_mult, conv_mult)`**:
   - `awareness`: `(1.15, 0.90)`
   - `acquisition`: `(1.00, 1.10)`
   - `retention`: `(0.95, 1.15)`
   - `reactivation`: `(1.05, 1.05)`
   - `crisis_recovery`: `(1.10, 0.95)`

2. **Satisfaction Modifier**:
   - `sat_mod = clamp(1.00 + (customer_satisfaction - 50.00) * 0.004, 0.75, 1.20)`

3. **Impressions & Reach**:
   - `impressions_c = round((A_c / c.cpm_inr) * 1000)`
   - `reach_c = min(u.estimated_market_size, round(impressions_c * c.reach_ratio))`

4. **Clicks & Conversions (Customer Acquisition)**:
   - `affinity = u.channel_affinities[c.slug]`
   - `effective_ctr_c = clamp(c.base_ctr_percent * ctr_mult * u.response_multiplier * affinity, 0.10, 35.00)`
   - `clicks_c = round(impressions_c * effective_ctr_c / 100)`
   - `effective_conv_c = clamp(c.base_conversion_rate_percent * conv_mult * affinity * sat_mod, 0.10, 40.00)`
   - `conversions_c = round(clicks_c * effective_conv_c / 100)`
   - `cac_c = A_c / conversions_c` (if `conversions_c > 0`, else `None`)
   - `demand_orders_c = round(conversions_c * u.orders_per_customer)`

## 3. Post-Simulation Attribution & ROI

After `simulate_turn(...)` enforces `orders_fulfilled = min(total_demand, delivery_capacity, team_capacity)`:

- `attributable_orders = min(sim.orders_fulfilled, round(campaign_demand * sim.fulfilment_rate / 100))`
- `unfulfilled_campaign_orders = max(0, campaign_demand - attributable_orders)`
- `revenue_per_order = net_aov * 0.22 + 25.00`
- `attributable_revenue = attributable_orders * revenue_per_order`
- `campaign_roi (%) = ((attributable_revenue - total_spent) / total_spent) * 100`
- Each channel receives attributable orders and revenue proportional to its share of `customers_acquired`, yielding exact per-channel `actual_revenue` and `actual_roi`.

## 4. Business Intelligence Insights

Stored in `campaign_execution_results.insights_json` separately from raw numeric columns:
- `most_efficient_channel`: Channel with lowest actual CAC.
- `highest_roi_channel`: Channel with highest actual ROI.
- `audience_response`: Audience multiplier, total acquired customers, blended CAC.
- `cost_effectiveness`: Positive vs net-investment ROI verdict.
- `operational_capacity_impact`: Whether campaign demand overflowed delivery/team capacity (`capacity_constrained`, unfulfilled orders).
- `business_state_impact`: Exact `cash_delta`, `satisfaction_delta`, and net operational assessment.
