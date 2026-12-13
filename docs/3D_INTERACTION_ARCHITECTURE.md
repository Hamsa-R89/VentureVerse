# VentureVerse — 3D Interaction Architecture

## 1. Library Evaluation & Decision
- **Selected:** Direct **Three.js** (`three` + `@types/three`) wrapped in a dedicated React component (`frontend/src/components/3d/IsometricScene.tsx`), lazy-loaded via `React.lazy()`.
- **Why not `@react-three/fiber` v8:** VentureVerse runs **React 19**; direct Three.js avoids React 18 peer-dependency conflicts, eliminates extra reconciler overhead, and provides deterministic WebGL disposal and fallback handling.
- **Bundle Impact:** `IsometricScene` compiles into its own code-split chunk (`139.57 kB` gzip) and only downloads on routes that mount a 3D scene. Core app entry chunk is `107.88 kB` gzip.

## 2. Implemented 3D Interactions
1. **OrbitControls:** Smooth damped camera rotation, scroll zoom (`minDistance: 6`, `maxDistance: 19`), polar angle clamping (`Math.PI / 2.2`), and subtle auto-rotation (disabled automatically under `reducedMotion`).
2. **Raycaster Hover Highlighting:** Moving the pointer over any department building elevates emissive intensity (`0.16 → 0.55`), scales the building (`1.04x`), and displays a floating glassmorphism tooltip with live persisted metrics.
3. **Click Navigation:** Clicking any building in `StartupHubPage` or `DashboardPage` navigates directly to its real workspace (`Marketing Arena`, `Finance Control`, `Decision Arena`, `Boardroom Crisis`, `Business Mentor AI`).
4. **State-Driven Beacons:** Rooftop status caps dynamically color-shift based on persisted PostgreSQL `BusinessState` (`healthy` department accent, `warning` amber `#F6B94B`, `critical` rose `#FF647C`).
5. **Performance & Fallbacks:**
   - Pixel ratio capped at `Math.min(devicePixelRatio, 2)`.
   - Clean `useEffect` teardown (`cancelAnimationFrame`, event listeners, `controls.dispose()`, `renderer.dispose()`).
   - Automatic fallback to an accessible keyboard-navigable department grid when WebGL is unavailable, `disable3D` is toggled, or the user clicks "Accessible Grid".
