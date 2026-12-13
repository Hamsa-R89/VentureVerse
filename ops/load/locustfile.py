"""VentureVerse controlled load test using Locust.

Measures concurrent authentication, scenario discovery, game session creation,
deterministic simulation decision concurrency, and API latency against the live
containerized stack (Nginx -> FastAPI -> PostgreSQL 18 + Redis 7).

Run headless (modest controlled load):
  locust -f ops/load/locustfile.py --headless -u 10 -r 2 -t 20s --host http://127.0.0.1:8088
"""

from __future__ import annotations

import uuid
from locust import HttpUser, between, task


class VentureVerseLearnerUser(HttpUser):
    """Simulates a real learner registering, creating a QuickBite session, and running decisions."""

    wait_time = between(0.4, 1.2)

    def on_start(self) -> None:
        unique = uuid.uuid4().hex[:10]
        self.email = f"load_{unique}@example.com"
        self.password = "LoadTestPass123!"
        self.access_token: str | None = None
        self.session_id: str | None = None
        self.decision_seq = 0

        # 1. Register unique learner account
        reg = self.client.post(
            "/api/v1/auth/register",
            json={"full_name": f"Load Learner {unique}", "email": self.email, "password": self.password},
            name="/api/v1/auth/register",
        )
        if reg.status_code == 201:
            self.access_token = reg.json()["tokens"]["access_token"]
            # 2. Fetch QuickBite scenario and create a game session
            scen_resp = self.client.get(
                "/api/v1/scenarios",
                headers=self._auth_headers(),
                name="/api/v1/scenarios",
            )
            if scen_resp.status_code == 200 and scen_resp.json():
                scenario_slug = scen_resp.json()[0]["slug"]
                sess_resp = self.client.post(
                    "/api/v1/sessions",
                    json={"scenario_slug": scenario_slug},
                    headers=self._auth_headers(),
                    name="/api/v1/sessions",
                )
                if sess_resp.status_code == 201:
                    self.session_id = sess_resp.json()["id"]

    def _auth_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.access_token}"} if self.access_token else {}

    @task(3)
    def check_health_and_profile(self) -> None:
        self.client.get("/api/v1/health", name="/api/v1/health")
        if self.access_token:
            self.client.get("/api/v1/learners/me", headers=self._auth_headers(), name="/api/v1/learners/me")

    @task(2)
    def inspect_business_state(self) -> None:
        if not self.session_id:
            return
        self.client.get(
            f"/api/v1/sessions/{self.session_id}/state",
            headers=self._auth_headers(),
            name="/api/v1/sessions/{id}/state",
        )

    @task(2)
    def submit_simulation_decision(self) -> None:
        if not self.session_id or self.decision_seq >= 4:
            return
        self.decision_seq += 1
        headers = {
            **self._auth_headers(),
            "Idempotency-Key": f"load-{self.session_id}-{self.decision_seq}",
        }
        self.client.post(
            f"/api/v1/sessions/{self.session_id}/decisions",
            json={
                "decision_type": "marketing",
                "summary": f"Controlled load test decision #{self.decision_seq}",
                "rationale": "Testing deterministic simulation concurrency and PostgreSQL row locking under load.",
                "marketing_spend": "10000.00",
                "delivery_capacity_investment": "5000.00",
            },
            headers=headers,
            name="/api/v1/sessions/{id}/decisions",
        )

    @task(1)
    def verify_login_path(self) -> None:
        self.client.post(
            "/api/v1/auth/login",
            json={"email": self.email, "password": self.password},
            name="/api/v1/auth/login",
        )
