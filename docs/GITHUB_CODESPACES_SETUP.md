# VentureVerse — GitHub Codespaces Setup Guide

Run the complete **VentureVerse** full-stack application (PostgreSQL 18, Redis 7, FastAPI backend, Alembic migrations, React 19 + Three.js frontend, and optional Google Gemini AI) directly in your browser using **GitHub Codespaces**—with zero local Docker, Python, or Node.js installation required.

---

## 1. Quick Start for Teammates (6 Steps)

1. Open the repository on GitHub: `https://github.com/Hamsa-R89/VentureVerse`
2. Click the green **`<> Code`** button.
3. Select the **`Codespaces`** tab.
4. Click **`Create codespace on main`**.
5. Wait **2–4 minutes** for Docker images to build and services to start automatically (watch progress in the integrated terminal).
6. When ready, click **`Open in Browser`** on the forwarded port **`8080` (`VentureVerse App`)** — or open the **Ports** tab in VS Code and click the globe icon next to port `8080`.

> **First Startup Note:** The first launch builds the backend and frontend containers inside the Codespace. Subsequent restarts of the same Codespace reuse cached layers and preserved PostgreSQL data (`ventureverse_pgdata`), starting in under 30 seconds.

---

## 2. How the Codespaces Architecture Works

| Component | Configuration | Network & Security |
| :--- | :--- | :--- |
| **Dev Container** | `.devcontainer/devcontainer.json` (`ubuntu-24.04` + `docker-in-docker:2`) | Requests 2 CPUs / 4 GB RAM / 32 GB storage |
| **Compose Override** | `docker-compose.yml` + `docker-compose.codespaces.yml` | Runs only the 5 core services (`postgres`, `redis`, `migrate`, `backend`, `frontend`) to save Codespace RAM |
| **Bootstrap Script** | `.devcontainer/start-codespace.sh` | Generates ephemeral dev-only secrets (never committed), preserves existing data on restart, runs Alembic migrations (`20261213_0012`), and verifies `/api/v1/ready` |
| **Single Forwarded Port** | Port **`8080`** (`visibility: "private"`, HTTPS) | Nginx serves the React 19 / Three.js SPA and reverse-proxies `/api/` → `http://backend:8000/api/` on the **same origin**, so `HttpOnly` refresh cookies (`vv_refresh_token`), `Secure`, `SameSite=Lax`, and double-submit CSRF (`X-CSRF-Token`) work natively |
| **Internal-Only Services** | PostgreSQL 18 (`5432`), Redis 7 (`6379`), FastAPI (`8000`) | **Not exposed publicly.** Monitoring (`prometheus`, `grafana`, `alertmanager`) is intentionally excluded from Codespaces startup |

---

## 3. Providing Your Own Google Gemini API Key (Optional)

Deterministic business simulation, QuickBite 9-lesson tutorial, Startup Idea Studio configuration, Marketing Arena, Boardroom Crisis, and Educator Classrooms **all work without a Gemini API key**.

To enable live Google Gemini AI features (Concept Connector, Socratic Business Mentor, Learning Evaluator, 6 Specialist Advisors, and AI Business Model generation):

### Option A — Recommended: GitHub Codespaces User Secret (Zero File Editing)
1. Go to GitHub **Settings → Codespaces → Secrets → New secret**.
2. Name: `GEMINI_API_KEY`
3. Value: Your personal Google AI Studio Gemini API key.
4. Grant repository access to `Hamsa-R89/VentureVerse`.
5. Create (or restart) your Codespace—`.devcontainer/start-codespace.sh` automatically writes it into the gitignored `backend/.env` without ever printing it to logs.

### Option B — Manual Inside an Existing Codespace
1. Open `backend/.env` inside the Codespace (this file is gitignored—**never commit it**).
2. Replace `GEMINI_API_KEY=...` with your personal key.
3. Restart only the backend container:
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.codespaces.yml up -d --force-recreate backend
   ```

---

## 4. Verifying Service Health Inside Codespaces

Run these commands in the Codespace terminal:

```bash
# Check container health
docker compose -f docker-compose.yml -f docker-compose.codespaces.yml ps

# Check backend liveness and DB + Redis readiness through the Nginx frontend proxy
curl -s http://127.0.0.1:8080/api/v1/health
curl -s http://127.0.0.1:8080/api/v1/ready

# Confirm Alembic migration head (expected: 20261213_0012 (head))
docker exec ventureverse-backend alembic current
```

---

## 5. Useful Commands & Troubleshooting

| Issue | Solution |
| :--- | :--- |
| **Frontend shows 502 Bad Gateway right after creation** | Backend or migrations are still finishing. Wait 15 seconds and check `docker compose -f docker-compose.yml -f docker-compose.codespaces.yml logs -f backend migrate`. |
| **Port 8080 didn't open automatically** | Open the **Ports** tab in the bottom VS Code panel, hover over port `8080` (`VentureVerse App`), and click the **Open in Browser** globe icon. |
| **Port visibility** | Port `8080` defaults to **`Private`** (only your authenticated GitHub account can access it). Do **not** set PostgreSQL, Redis, or backend ports to Public. |
| **Restart services manually** | Run `bash .devcontainer/start-codespace.sh` (preserves PostgreSQL data). |
| **AI endpoints return `503 ai_provider_unavailable`** | `GEMINI_API_KEY` is not configured or has reached quota; see Section 3 above. Deterministic simulation continues working normally. |
| **Resetting a broken Codespace database (destructive — dev only)** | Only if you intentionally want a blank database inside your personal Codespace: `docker compose -f docker-compose.yml -f docker-compose.codespaces.yml down -v && bash .devcontainer/start-codespace.sh`. |

---

## 6. GitHub Codespaces Usage & Cost Guidance

- **GitHub Free Plan Quota:** Personal GitHub accounts include **120 core-hours/month** and **15 GB storage/month** free.
  - On a **2-core** Codespace (requested by `hostRequirements.cpus: 2`), that equals **60 hours/month free**.
  - On a **4-core** Codespace, that equals **30 hours/month free**.
- **Best Practices to Stay Free:**
  - **Stop your Codespace** when finished (`Codespaces: Stop Current Codespace` from the VS Code Command Palette) so idle minutes don't consume core-hours.
  - Delete old Codespaces you no longer need (stopped Codespaces still use storage quota).
  - Never use GitHub Codespaces as a permanent production server—Codespaces are ephemeral cloud development environments.
