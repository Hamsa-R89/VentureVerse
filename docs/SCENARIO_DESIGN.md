# VentureVerse — QuickBite Scenario Design

## 1. Scenario Identity

| Attribute | Value |
| :--- | :--- |
| **Slug** | `quickbite-bengaluru` |
| **Title** | QuickBite: Hyperlocal Food Delivery in Bengaluru |
| **Industry** | Food Delivery |
| **Location** | Bengaluru (Indiranagar, Koramangala, HSR Layout, Whitefield) |
| **Currency** | INR (`₹`) |
| **Starting Capital** | `₹5,00,000.00` (`Decimal("500000.00")`) |
| **Simulation Horizon** | 12 turns |
| **Difficulty** | `standard` |

## 2. Initial Conditions & Operational Assumptions

Stored in `scenarios.initial_state_config` and snapshotted onto each `game_sessions.settings_snapshot` at session creation:

- **Base fixed overhead:** `₹65,000.00` per turn (hub rent, cloud infrastructure, core team).
- **Default Average Order Value (AOV):** `₹320.00` (configurable per turn between `₹150.00` and `₹800.00`).
- **Platform take rate:** `22%` commission on net order value + `₹25.00` delivery fee per fulfilled order.
- **Variable delivery cost:** `₹38.00` per fulfilled order (reducible down to `₹24.00` via Technology investments).
- **Initial active customers:** `150`
- **Initial delivery capacity:** `350` orders/turn (`₹250.00` per +1 order/turn expansion).
- **Initial team capacity:** `400` orders/turn (`₹300.00` per +1 order/turn expansion).
- **Initial KPIs:** Customer satisfaction `72.00`, retention `68.00%`, brand reputation `55.00`, team morale `75.00`, tech efficiency `50.00`.
- **Cash guardrail:** `allow_negative_cash = false` (no overdraft facility; decisions resulting in negative cash are rejected).

## 3. Five Business Departments

Persisted in `departments` and linked via `department_relationships` (Alembic migration `20261212_0003`):

1. **Marketing** (`marketing`) — Customer acquisition, promotional discounts, CAC, Marketing ROI, brand reputation.
2. **Finance** (`finance`) — Cash runway (`₹5,00,000`), revenue, fixed/variable operating costs, net profit, capital allocation.
3. **Operations** (`operations`) — Rider fleet delivery capacity, order fulfilment, fulfilment rate, delivery performance.
4. **HR** (`hr`) — Operations/support team capacity, hiring & training, team utilization, employee morale & productivity.
5. **Technology** (`technology`) — Dispatch routing efficiency, variable delivery cost reduction, delivery performance.

## 4. Missions

1. `M1_LAUNCH_FOUNDATIONS` (Turn 1, Concept: Cash Flow)
2. `M2_MARKETING_ARENA` (Turn 3, Concept: Marketing ROI)
3. `M3_SCALE_OPERATIONS` (Turn 6, Concept: Delivery Capacity)
4. `M4_PROFITABLE_GROWTH` (Turn 9, Concept: Profit)

## 5. Seeding

Run idempotently from `backend/`:
```powershell
.\.venv\Scripts\python.exe -m app.services.seed_service
```
