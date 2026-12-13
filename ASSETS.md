# VentureVerse — Visual Assets & Licensing

All visual, 3D architectural, and icon assets currently bundled in VentureVerse are either **procedurally constructed in TypeScript / Three.js** or sourced from permissive open-source libraries. No third-party proprietary artwork is copied or included.

## 1. Bundled Visual & 3D Systems

| Asset / System | Source & Location | License |
|---|---|---|
| **Realistic 3D Miniature World Engine** (`MiniatureHQNightScene`, `MiniatureCampusScene`, `MiniatureBoardroomScene`, `MiniatureDepartmentScene`, `sceneUtils`) | Original architectural PBR Three.js scenes, canvas window/monitor/plaza textures, and lighting in `frontend/src/components/three/` | Original Project Code (Three.js — MIT) |
| **Articulated Miniature Business Stand-Ins & GLB Loader System** | `frontend/src/components/three/characters/CharacterSystem.ts` (`GLTFLoader` + `THREE.AnimationMixer` ready) | Original Project Code (Three.js — MIT) |
| **UI Icons** | `lucide-react` vector icon library | ISC License |
| **Charts & Concept Graph** | `recharts` & `@xyflow/react` | MIT License |
| **Typography** | System / Inter / Plus Jakarta Sans web font stack | SIL Open Font License 1.1 |
| **Design System & Glassmorphism CSS** | Original Tailwind CSS v4 tokens in `frontend/src/index.css` | Original Project Code |

## 2. Rigged 3D Human Character Assets (`.glb` Drop-In Specification)

> **Transparency Notice:** No licensed third-party rigged `.glb`/`.gltf` human character models are bundled in `frontend/public/models/characters/` in this repository. Until licensed rigged `.glb` models are supplied, `CharacterSystem.ts` renders clearly labeled **articulated architectural miniature stand-in figures** (`isProceduralStandIn: true`) and never claims them to be photorealistic rigged human meshes.

### Drop-In Integration Path
Place licensed (CC0, MIT, or commercially licensed) rigged `.glb` humanoid models with skeletal animations into `frontend/public/models/characters/`:

| Role | Drop-In Path | Expected Animation Clips (`THREE.AnimationMixer`) |
|---|---|---|
| Founder / CEO | `frontend/public/models/characters/founder.glb` | `Idle`, `Walk`, `Sit`, `Stand`, `Talk`, `Listen`, `Present` |
| Chief Executive | `frontend/public/models/characters/ceo.glb` | `Idle`, `Sit`, `Stand`, `Talk`, `Listen`, `Present` |
| CFO (Finance) | `frontend/public/models/characters/cfo.glb` | `Idle`, `Sit`, `Talk`, `Listen`, `Point`, `Type` |
| CMO (Marketing) | `frontend/public/models/characters/cmo.glb` | `Idle`, `Sit`, `Talk`, `Listen`, `Gesture`, `Present` |
| COO (Operations) | `frontend/public/models/characters/coo.glb` | `Idle`, `Sit`, `Talk`, `Listen`, `Point`, `React` |
| HR Director | `frontend/public/models/characters/hr.glb` | `Idle`, `Sit`, `Talk`, `Listen`, `Gesture` |
| CTO (Technology) | `frontend/public/models/characters/cto.glb` | `Idle`, `Sit`, `Talk`, `Listen`, `Type`, `Point` |
| Team Specialist | `frontend/public/models/characters/employee.glb` | `Idle`, `Sit`, `Type`, `Walk`, `Talk` |

### Recommended Permissive Sources
- **Ready Player Me / Mixamo-compatible CC0 rigs** or **Quaternius / Kenney / Khronos glTF Sample Assets** (verify per-file license before committing).
- Keep per-avatar vertex counts lightweight (under 15k triangles, Draco/WebP textures) to preserve 60fps miniature rendering.
