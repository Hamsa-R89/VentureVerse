# VentureVerse — 3D UI/UX Design System

## 1. Visual Identity & Color Tokens (`frontend/src/index.css`)

| Token | Hex / Value | Usage |
|---|---|---|
| `--vv-bg-deep` | `#0B1020` | Primary application canvas & WebGL fog |
| `--vv-bg-secondary` | `#111A2E` | Secondary panels, 3D platform base, tooltips |
| `--vv-bg-elevated` | `#18243A` | Elevated modals, 3D building geometry, active controls |
| `.vv-glass` | `rgba(17, 26, 46, 0.72)` + `blur(14px)` | Standard workspace containers with fine `rgba(148,163,184,0.16)` borders |
| `--vv-accent-primary` | `#8B7CFF` | Primary interactive CTA, active navigation, HQ beacon |
| `--vv-accent-secondary` | `#37D6C0` | Marketing/analytics highlights, secondary actions |
| `--vv-accent-ai` | `#A78BFA` | AI mentor character badges and subtle glow accents |
| `--vv-positive` | `#39D9A5` | Positive financial/mastery status |
| `--vv-warning` | `#F6B94B` | Caution, educational assumptions, planned specs |
| `--vv-critical` | `#FF647C` | Crisis alerts, cash warnings, error banners |
| `--vv-text-primary` | `#F5F7FF` | Headings, KPI numerals (`tabular-nums`) |
| `--vv-text-secondary` | `#9BA9C2` | Body copy, metadata, labels |

## 2. Typography
- **Display / Headings:** `Plus Jakarta Sans` (`-0.015em` tracking)
- **Body / UI / Data:** `Inter` with `tabular-nums` for INR currency and simulation KPIs

## 3. Global Reusable Components (`frontend/src/components/`)
- `ui/Primitives.tsx`: `GlassPanel` (`Card` alias), `GlowButton`, `MetricCard` (`MetricTile`), `Badge`, `StatusIndicator`, `AnimatedProgressBar`, `ChartPanel`, `ConfirmationDialog`, `LoadingScene` (`LoadingBlock`), `ErrorState` (`ErrorBanner`), `SuccessBanner`, `InfoCallout`, `EmptyState`.
- `ai/AICharacterCard.tsx`: Consistent visual identity for **Concept Connector AI**, **Socratic Business Mentor**, and **Learning Evaluator AI**, reacting to `idle`, `thinking`, `ready`, and `error` states.
- `3d/IsometricScene.tsx`: Interactive Three.js WebGL startup environment with automatic accessible non-3D fallback.
- `layout/AppShell.tsx`: Collapsible sidebar, top bar HUD (journey badge, active session turn & cash balance, 3D On/Off toggle, Reduced Motion toggle, sign out), mobile drawer.

## 4. Accessibility & Motion Governance (`frontend/src/context/AccessibilityContext.tsx`)
- Honors OS `prefers-reduced-motion: reduce` automatically and exposes persistent top-bar toggles (`3D On/Off`, `Motion Full/Reduced`).
- Every 3D scene includes a one-click **Accessible Grid** toggle rendering keyboard-navigable department cards with identical click navigation and live metrics.
