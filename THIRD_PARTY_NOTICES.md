# VentureVerse — Third-Party Notices & Open-Source Compliance

**Project:** VentureVerse (Proprietary — All Rights Reserved; see [LICENSE](LICENSE) and [COPYRIGHT.md](COPYRIGHT.md))  
**Audit Date:** December 23, 2026  
**Verification Basis:** Installed package metadata in `frontend/node_modules`, `frontend/package-lock.json`, `backend/.venv`, `backend/requirements*.txt`, `frontend/index.html`, `ASSETS.md`, `Dockerfile`s, and `docker-compose*.yml`.

VentureVerse incorporates and relies on third-party open-source software, fonts, icons, and container images. All third-party components remain the property of their respective copyright holders and are governed strictly by their own respective licenses. Nothing in VentureVerse's proprietary license overrides any third-party license.

---

## 1. Frontend Runtime Dependencies (Bundled / Distributed in Web App)

| Component | Version | License | Source | Usage | Attribution / Notice |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `react` | `19.3.1` | `MIT` | https://react.dev/ | Core UI library for VentureVerse SPA | `Copyright (c) Meta Platforms, Inc. and affiliates.` |
| `react-dom` | `19.3.1` | `MIT` | https://react.dev/ | Browser DOM renderer for React 19 | `Copyright (c) Meta Platforms, Inc. and affiliates.` |
| `react-router-dom` | `7.18.7` | `MIT` | https://github.com/remix-run/react-router | Client-side SPA routing and protected routes | `Copyright (c) React Training LLC 2015-2019; Remix Software Inc. & Shopify Inc.` |
| `@tanstack/react-query` | `5.108.7` | `MIT` | https://tanstack.com/query | Server state fetching, caching, and mutations | `Copyright (c) 2021-present Tanner Linsley` |
| `three` | `0.187.0` | `MIT` | https://threejs.org/ | 3D WebGL engine (3D HQ, Miniature HQ, Startup City, Startup Rush) | `Copyright © 2010-2026 three.js authors` |
| `@types/three` | `0.187.0` | `MIT` | https://github.com/DefinitelyTyped/DefinitelyTyped | TypeScript type definitions for Three.js | `Copyright (c) Microsoft Corporation.` |
| `lucide-react` | `0.475.0` | `ISC` *(portions `MIT`)* | https://lucide.dev | Vector UI icon library | `Copyright (c) for portions of Lucide are held by Cole Bemis 2013-2022 as part of Feather (MIT). All other copyright (c) for Lucide are held by Lucide Contributors 2022 (ISC).` |
| `recharts` | `2.15.4` | `MIT` | https://github.com/recharts/recharts | Financial, analytics, and mastery charts | `Copyright (c) 2015-present recharts` |
| `@xyflow/react` | `12.12.1` | `MIT` | https://reactflow.dev | Interactive Concept Connector knowledge graph | `Copyright (c) 2019-2025 webkid GmbH` |

---

## 2. Frontend Build, Styling & Test Tooling (`devDependencies`)

| Component | Version | License | Source | Usage | Attribution / Notice |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `typescript` | `5.9.3` | `Apache-2.0` | https://www.typescriptlang.org/ | Static type checking and compilation | Microsoft Corporation (Apache License 2.0) |
| `vite` | `6.4.6` | `MIT` | https://vite.dev | Frontend dev server and production bundler | `Copyright (c) 2019-present, VoidZero Inc. and Vite contributors` |
| `@vitejs/plugin-react` | `4.7.0` | `MIT` | https://github.com/vitejs/vite-plugin-react | React Fast Refresh / JSX transform for Vite | `Copyright (c) 2019-present, Yuxi (Evan) You and Vite contributors` |
| `tailwindcss` | `4.3.5` | `MIT` | https://tailwindcss.com | Utility CSS framework for Teal Fusion UI | `Copyright (c) Tailwind Labs, Inc.` |
| `@tailwindcss/vite` | `4.3.5` | `MIT` | https://tailwindcss.com | Vite plugin for Tailwind CSS v4 | `Copyright (c) Tailwind Labs, Inc.` |
| `vitest` | `3.2.7` | `MIT` | https://github.com/vitest-dev/vitest | Frontend unit & integration test runner | `Copyright (c) 2021-Present Vitest Team` |
| `@testing-library/react` | `16.3.3` | `MIT` | https://github.com/testing-library/react-testing-library | React component testing utilities | `Copyright (c) 2017-Present Kent C. Dodds` |
| `@testing-library/jest-dom` | `6.9.1` | `MIT` | https://github.com/testing-library/jest-dom | DOM assertion matchers for Vitest | `Copyright (c) 2017 Kent C. Dodds` |
| `@testing-library/user-event` | `14.6.15` | `MIT` | https://github.com/testing-library/user-event | User interaction simulation in tests | `Copyright (c) 2020 Giorgio Polvara` |
| `jsdom` | `26.1.0` | `MIT` | https://github.com/jsdom/jsdom | Simulated DOM environment for Vitest | `Copyright (c) 2010 Elijah Insua` |
| `@playwright/test` | `1.66.0` | `Apache-2.0` | https://playwright.dev | Browser E2E test automation | Microsoft Corporation (Apache License 2.0) |
| `@types/react` / `@types/react-dom` | `19.3.3` / `19.3.0` | `MIT` | https://github.com/DefinitelyTyped/DefinitelyTyped | TypeScript definitions for React / React DOM | `Copyright (c) Microsoft Corporation.` |

---

## 3. Backend Runtime Dependencies (`backend/requirements.txt`)

| Component | Version | License | Source | Usage | Attribution / Notice |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `fastapi` | `0.168.0` | `MIT` | https://github.com/fastapi/fastapi | Backend REST API framework | `Copyright (c) 2018 Sebastián Ramírez` |
| `uvicorn` | `0.56.0` | `BSD-3-Clause` | https://github.com/Kludex/uvicorn | ASGI web server running FastAPI | `Copyright © 2017-present, Encode OSS Ltd.` |
| `pydantic` | `2.14.4` | `MIT` | https://github.com/pydantic/pydantic | Request/response schema validation | `Copyright (c) 2017 to present Pydantic Services Inc. and individual contributors.` |
| `pydantic-settings` | `2.16.4` | `MIT` | https://github.com/pydantic/pydantic-settings | Environment-driven backend configuration | `Copyright (c) 2022 Samuel Colvin and other contributors` |
| `email-validator` | `2.4.0` | `Unlicense` | https://github.com/JoshData/python-email-validator | Email syntax validation for auth schemas | Public domain dedication (`Unlicense`) |
| `python-dotenv` | `1.2.4` | `BSD-3-Clause` | https://github.com/theskumar/python-dotenv | Local `.env` loading | `Copyright (c) 2014, Saurabh Kumar; 2013, Ted Tieken; 2013, Jacob Kaplan-Moss` |
| `SQLAlchemy` | `2.1.10` | `MIT` | https://www.sqlalchemy.org | ORM, connection pooling, and SQL queries | `Copyright 2005-2026 SQLAlchemy authors and contributors` |
| `alembic` | `1.20.1` | `MIT` | https://alembic.sqlalchemy.org | Database schema migrations | `Copyright 2009-2026 Michael Bayer.` |
| `psycopg` & `psycopg-binary` | `3.3.10` | **`LGPL-3.0-only`** | https://psycopg.org/ | PostgreSQL v3 database driver (unmodified, dynamically imported) | `Copyright (C) 2020-2026 The Psycopg Team (LGPL-3.0-only)` |
| `PyJWT` | `2.15.1` | `MIT` | https://github.com/jpadilla/pyjwt | JWT access token signing & verification | `Copyright (c) 2015-2022 José Padilla` |
| `bcrypt` | `5.1.0` | `Apache-2.0` | https://github.com/pyca/bcrypt/ | Password hashing | Python Cryptographic Authority (Apache License 2.0) |
| `redis` (`redis-py`) | `5.3.1` | `MIT` | https://github.com/redis/redis-py | Redis client for distributed rate limiting | `Copyright (c) 2022-2023, Redis, Inc.` |
| `google-genai` | `1.75.0` | `Apache-2.0` | https://github.com/googleapis/python-genai | Official Python SDK for Google Gemini API | Google LLC (Apache License 2.0) |
| `prometheus-client` | `0.26.0` | `Apache-2.0 AND BSD-2-Clause` | https://github.com/prometheus/client_python | `/metrics` Prometheus instrumentation | Prometheus Authors (Apache-2.0 / BSD-2-Clause) |
| `sentry-sdk` | `3.1.0` | `MIT` | https://github.com/getsentry/sentry-python | Optional error tracking integration | `Copyright (c) 2018 Functional Software, Inc. dba Sentry` |
| `httpx` | `0.29.0` | `BSD-3-Clause` | https://github.com/encode/httpx | HTTP client used in tests & SDK transport | `Copyright © 2019, Encode OSS Ltd.` |
| `pytest` | `9.2.0` | `MIT` | https://docs.pytest.org/ | Backend automated test suite | `Copyright (c) 2004 Holger Krekel and others` |

### Backend Development Tools (`backend/requirements-dev.txt`, Not Distributed in Production Runtime)
- `ruff` (`0.17.7`, `MIT`, `Copyright (c) 2022 Charles Marsh`, https://docs.astral.sh/ruff)
- `pip-audit` (`2.10.1`, `Apache-2.0`, https://pypi.org/project/pip-audit/)
- `locust` (`2.48.0`, `MIT`, `Copyright (c) 2009-2026, Carl Byström, Jonatan Heyman, Lars Holmberg`, https://locust.cloud/)

---

## 4. Notable Transitive Dependencies with Attribution or Weak-Copyleft Terms

| Component | Version | License | Scope | Compliance Note |
| :--- | :--- | :--- | :--- | :--- |
| `certifi` | `2026.11.20` | `MPL-2.0` | Backend runtime (via `httpx`/`sentry-sdk`) | Mozilla CA bundle; unmodified, file-level MPL-2.0. |
| `lightningcss` (and platform binaries) | `1.33.0` | `MPL-2.0` | Frontend build-time only (via Tailwind CSS v4) | Unmodified CSS parser/minifier; not shipped in browser bundle. |
| `caniuse-lite` | `1.0.30001833` | `CC-BY-4.0` | Frontend build-time only | Browser compatibility data (Can I Use / Alexis Deveria); attribution preserved here. |
| `bidict` | `0.24.1` | `MPL-2.0` | Backend dev-only (via `locust`) | Not included in production backend image. |

---

## 5. Fonts & Bundled Visual Assets

| Asset | Version / Source | License | Usage | Attribution / Notice |
| :--- | :--- | :--- | :--- | :--- |
| **Inter** (Web Font) | Loaded via Google Fonts (`frontend/index.html`) | `OFL-1.1` (SIL Open Font License 1.1) | Primary UI sans-serif typography | The Inter Project Authors (https://rsms.me/inter/) |
| **Plus Jakarta Sans** (Web Font) | Loaded via Google Fonts (`frontend/index.html`) | `OFL-1.1` (SIL Open Font License 1.1) | Display headings typography | Tokotype / Plus Jakarta Sans Project Authors |
| **3D Models (`frontend/public/`)** | None bundled (`0` third-party `.glb`/image files) | N/A | All 3D scenes & stand-in characters are original procedural Three.js code | See [ASSETS.md](ASSETS.md) |

---

## 6. Deployment Infrastructure & Container Images (Separate Services — Not Bundled into VentureVerse Source)

| Component / Image | Tag / Version in Repo | License | Source | Role |
| :--- | :--- | :--- | :--- | :--- |
| **PostgreSQL** (`postgres:18-alpine`) | `18` | `PostgreSQL` | https://www.postgresql.org/ | Relational database server |
| **Redis** (`redis:7-alpine`) | `7` *(7.4+)* | `RSALv2` / `SSPLv1` *(see note below)* | https://redis.io/ | Internal rate-limiting & cache server |
| **Nginx** (`nginx:stable-alpine`) | `stable` | `BSD-2-Clause` | https://nginx.org/ | Static SPA web server & `/api/` reverse proxy |
| **Caddy** (`caddy:2.9-alpine`) | `2.9` | `Apache-2.0` | https://caddyserver.com/ | Production TLS/HTTPS reverse proxy (`docker-compose.prod.yml`) |
| **Prometheus** (`prom/prometheus:v2.55.1`) | `v2.55.1` | `Apache-2.0` | https://prometheus.io/ | Internal metrics scraping |
| **Alertmanager** (`prom/alertmanager:v0.28.1`) | `v0.28.1` | `Apache-2.0` | https://prometheus.io/ | Internal alert routing |
| **Grafana** (`grafana/grafana:11.3.1`) | `11.3.1` | **`AGPL-3.0-only`** *(see note below)* | https://grafana.com/ | Internal observability dashboards (never publicly exposed) |
| **Python** (`python:3.12-slim`) | `3.12` | `PSF-2.0` *(Debian OS packages under respective licenses)* | https://www.python.org/ | Backend container runtime |
| **Node.js** (`node:22-alpine`) | `22` | `MIT` *(Alpine OS packages under respective licenses)* | https://nodejs.org/ | Frontend build-stage container only |

### Infrastructure License Compliance Notes
- **Grafana (`AGPL-3.0-only`):** VentureVerse runs stock, unmodified `grafana/grafana:11.3.1` as a separate internal-only monitoring container (never modified, never linked into VentureVerse code, never exposed publicly).
- **Redis (`RSALv2` / `SSPLv1`):** Used strictly as an internal application cache/rate-limiter; VentureVerse does not offer Redis itself as a managed database service.
- **PostgreSQL Driver (`psycopg`, `LGPL-3.0-only`):** Imported dynamically as a standard Python package without modification, preserving LGPL-3.0 compliance.

---

## 7. External Third-Party Services (Governed by Provider Terms of Service)

- **Google Gemini API:** External AI inference service accessed via HTTPS (`google-genai` SDK); governed by Google AI / Gemini API Terms of Service.
- **Render:** External cloud hosting platform used for public staging/deployment; governed by Render Terms of Service.
- **Sentry (Optional):** External error-tracking SaaS (disabled unless `SENTRY_DSN` is configured); governed by Sentry Terms of Service.
