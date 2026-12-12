# VentureVerse — Database Relationships & ERD

## 1. Entity Relationship Diagram

```mermaid
erDiagram
    users ||--o| learner_profiles : "has profile"
    users ||--o{ game_sessions : "plays"
    users ||--o{ student_decisions : "submits"
    users ||--o{ agent_interactions : "engages in"
    users ||--o{ learning_evaluations : "receives"
    users ||--o{ session_results : "earns"

    scenarios ||--o{ missions : "contains"
    scenarios ||--o{ business_concepts : "defines optional"
    scenarios ||--o{ game_sessions : "instantiates"
    scenarios ||--o{ session_results : "summarized in"

    business_concepts ||--o{ concept_relationships : "source of"
    business_concepts ||--o{ concept_relationships : "target of"
    business_concepts ||--o{ missions : "primary concept"
    business_concepts ||--o{ learning_evaluations : "evaluated on"

    game_sessions ||--|| business_states : "maintains current"
    game_sessions ||--o{ business_metric_snapshots : "records history"
    game_sessions ||--o{ campaigns : "runs"
    game_sessions ||--o{ crisis_events : "experiences"
    game_sessions ||--o{ stakeholder_reports : "receives"
    game_sessions ||--o{ student_decisions : "tracks"
    game_sessions ||--o{ agent_interactions : "logs"
    game_sessions ||--o{ learning_evaluations : "assesses"
    game_sessions ||--o| session_results : "concludes with"

    campaigns ||--o{ campaign_allocations : "splits budget across"

    missions ||--o{ game_sessions : "current mission"
    missions ||--o{ campaigns : "contextualizes"
    missions ||--o{ crisis_events : "contextualizes"
    missions ||--o{ student_decisions : "contextualizes"
    missions ||--o{ agent_interactions : "contextualizes"

    crisis_events ||--o{ student_decisions : "addressed by"
    crisis_events ||--o{ stakeholder_reports : "reported in"

    student_decisions ||--o{ learning_evaluations : "evaluated by"
```

## 2. Core Relationship Rules & Referential Integrity

| Parent Table | Child Table | Cardinality | Foreign Key | On Delete | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `users` | `learner_profiles` | 1 : 1 | `learner_profiles.user_id` | `CASCADE` | Profile cannot exist without its user. |
| `users` | `game_sessions` | 1 : N | `game_sessions.user_id` | `CASCADE` | A learner can play multiple sessions and replays. |
| `scenarios` | `game_sessions` | 1 : N | `game_sessions.scenario_id` | `RESTRICT` | Prevents accidental deletion of scenarios that have learner session history. |
| `scenarios` | `missions` | 1 : N | `missions.scenario_id` | `CASCADE` | Missions belong to a specific scenario. |
| `scenarios` | `business_concepts` | 1 : N (opt) | `business_concepts.scenario_id` | `SET NULL` | Concepts can be global or scenario-specific; deleting a scenario preserves reusable concepts. |
| `business_concepts` | `concept_relationships` | 1 : N (×2) | `source_concept_id`, `target_concept_id` | `CASCADE` | Removes graph edges if either concept is removed. |
| `game_sessions` | `business_states` | 1 : 1 | `business_states.session_id` | `CASCADE` | Each session owns exactly one live business state. |
| `game_sessions` | `business_metric_snapshots` | 1 : N | `business_metric_snapshots.session_id` | `CASCADE` | Turn-by-turn history tied to its session; unique on `(session_id, turn_number)`. |
| `game_sessions` | `campaigns` | 1 : N | `campaigns.session_id` | `CASCADE` | Marketing campaigns are strictly scoped to the session where created. |
| `campaigns` | `campaign_allocations` | 1 : N | `campaign_allocations.campaign_id` | `CASCADE` | Channel allocations belong to their parent campaign; unique on `(campaign_id, channel)`. |
| `game_sessions` | `crisis_events` | 1 : N | `crisis_events.session_id` | `CASCADE` | Crisis incidents occur within a specific session. |
| `game_sessions` | `stakeholder_reports` | 1 : N | `stakeholder_reports.session_id` | `CASCADE` | Stakeholder communications belong to a session (optionally linked to a `crisis_event_id`). |
| `game_sessions` | `student_decisions` | 1 : N | `student_decisions.session_id` | `CASCADE` | Every decision is tied to the exact session and learner (`user_id`). |
| `crisis_events` | `student_decisions` | 1 : N (opt) | `student_decisions.crisis_event_id` | `SET NULL` | Links a crisis response decision back to the triggering crisis. |
| `game_sessions` | `agent_interactions` | 1 : N | `agent_interactions.session_id` | `CASCADE` | Every AI interaction is anchored to both `session_id` and `user_id`. |
| `game_sessions` | `learning_evaluations` | 1 : N | `learning_evaluations.session_id` | `CASCADE` | Evaluations link to `session_id`, `user_id`, and optionally `decision_id` / `concept_id`. |
| `game_sessions` | `session_results` | 1 : 1 | `session_results.session_id` | `CASCADE` | One final result summary per session, linked to `user_id` and `scenario_id`. |

## 3. Data Isolation & Ownership Invariants

- **Session-level ownership**: `game_sessions.user_id` is the authoritative owner of a playthrough.
- **No cross-learner leakage**: All Phase 2+ service queries for `business_states`, `campaigns`, `crisis_events`, `stakeholder_reports`, `student_decisions`, `agent_interactions`, `learning_evaluations`, and `session_results` MUST filter by `session_id` verified against `current_user.id`.
- **Direct analytics access**: `student_decisions`, `agent_interactions`, `learning_evaluations`, and `session_results` also carry an indexed `user_id` FK so learner-wide progress dashboards and mastery analytics do not require multi-hop joins while still preserving session-level linkage.
