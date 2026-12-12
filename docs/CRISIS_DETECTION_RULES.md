# VentureVerse — Boardroom Crisis Detection Rules

All crises in `app/simulator/crisis_engine.py` are triggered **strictly deterministically** from persisted `BusinessState`, `BusinessMetricSnapshot`, `CampaignExecutionResult`, and `StudentDecision` data. Zero random crises are generated.

## Detection Thresholds (6 Categories)

| Category | Crisis Code | Deterministic Trigger Rule | Severity Rule |
| :--- | :--- | :--- | :--- |
| `financial` | `CRISIS_CASH_RUNWAY_PRESSURE` | `cash_balance < 40% of initial_capital` (`< ₹2,00,000`) **OR** `runway_turns < 3.0` (`cash_balance / monthly_burn_rate`) | `critical` if cash < 25% of initial capital, else `high` |
| `operational` | `CRISIS_DELIVERY_CAPACITY_OVERFLOW` | `unfulfilled_orders > 0` **AND** `fulfilment_rate < 85.00%` | `critical` if `fulfilment_rate < 60%`, else `high` |
| `customer_satisfaction` | `CRISIS_CUSTOMER_SATISFACTION_DROP` | `customer_satisfaction < 65.00` **OR** `customer_retention_rate < 60.00%` | `high` if satisfaction < 55, else `medium` |
| `marketing_demand` | `CRISIS_INEFFICIENT_MARKETING_ROI` | `latest_campaign_roi < -25.00%` **OR** (`latest_marketing_spend > ₹50,000` **AND** `unfulfilled_orders > 0`) | `high` if ROI < -50%, else `medium` |
| `human_resource` | `CRISIS_TEAM_CAPACITY_BURNOUT` | `team_utilization >= 95.00%` **OR** `team_morale < 65.00` | `high` if morale < 55, else `medium` |
| `technology` | `CRISIS_PLATFORM_TECH_DEGRADATION` | `delivery_performance < 75.00` **AND** `tech_efficiency_score < 55.00` | `high` if delivery_performance < 60, else `medium` |

## Duplicate Prevention
If an `active` or `escalated` `crisis_events` row already exists for `(session_id, crisis_code)`, detection skips creating a duplicate crisis.
