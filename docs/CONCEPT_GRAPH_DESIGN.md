# VentureVerse — Business Concept & Department Graph Design

## 1. Overview

VentureVerse models business education as a real, database-backed directed graph stored in PostgreSQL across four tables:
- `departments` (5 QuickBite departments)
- `department_relationships` (8 directed operational/financial edges)
- `business_concepts` (10 core concepts linked to departments via `department_id`)
- `concept_relationships` (14 directed causal/tradeoff/reinforcement edges)

## 2. Department Dependency Graph

```mermaid
flowchart LR
    Finance -->|funds| Marketing
    Finance -->|funds| Operations
    Finance -->|funds| HR
    Finance -->|funds| Technology
    Marketing -->|depends_on| Operations
    Operations -->|depends_on| HR
    Technology -->|enables| Operations
    HR -->|constrains| Operations
```

## 3. Business Concept Dependency Graph

```mermaid
flowchart TD
    CA["Customer Acquisition"] -->|impacts 0.90| REV["Revenue"]
    CA -->|tradeoff 0.80| CF["Cash Flow"]
    CR["Customer Retention"] -->|reinforces 0.95| REV
    CR -->|reinforces 0.85| MROI["Marketing ROI"]
    DC["Delivery Capacity"] -->|impacts 0.90| REV
    DC -->|impacts 0.92| CSAT["Customer Satisfaction"]
    EP["Employee Productivity"] -->|reinforces 0.80| DC
    EP -->|impacts 0.75| CSAT
    CSAT -->|impacts 0.95| CR
    CSAT -->|reinforces 0.70| CA
    OC["Operating Costs"] -->|impacts 0.95| PROF["Profit"]
    REV -->|component_of 1.00| PROF
    MROI -->|impacts 0.85| PROF
    PROF -->|impacts 1.00| CF
```

## 4. Authenticated Graph APIs (`/api/v1/scenarios`)

- `GET /api/v1/scenarios` — Discover active scenarios.
- `GET /api/v1/scenarios/{slug}` — Full scenario details, operational assumptions, departments, and missions.
- `GET /api/v1/scenarios/{slug}/departments` — All 5 departments + 8 directed inter-department relationships.
- `GET /api/v1/scenarios/{slug}/concepts` — All 10 concepts (supports `?category=` and `?department_slug=` filters).
- `GET /api/v1/scenarios/{slug}/concept-graph` — Complete node and edge payload for departments and concepts.
