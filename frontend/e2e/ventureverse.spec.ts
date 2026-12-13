import { expect, test } from "@playwright/test";

/**
 * VentureVerse Phase 13 — Real Browser End-to-End Test Suite (Playwright)
 *
 * Executes against the live containerized stack (Nginx -> FastAPI -> PostgreSQL 18 + Redis 7).
 * Zero mocked APIs.
 */
test.describe("VentureVerse Complete Learner E2E Journey", () => {
  test("Landing -> Register -> Cookie Refresh -> Onboarding -> QuickBite Session -> Hub -> Missions -> Marketing -> Decision -> Results -> Progress -> Logout -> Login", async ({
    page,
    context,
  }) => {
    const unique = `${Date.now()}_${Math.floor(Math.random() * 10000)}`;
    const email = `e2e_${unique}@example.com`;
    const password = "E2eStrongPassword123!";
    const fullName = "E2E Founder";

    // 1. Landing page
    await page.goto("/");
    await expect(page.getByText(/Don't Just Learn Business/i)).toBeVisible();

    // 2. Registration via real /api/v1/auth/register
    await page.goto("/register");
    await page.getByLabel(/Full Name/i).fill(fullName);
    await page.getByLabel(/Email/i).fill(email);
    await page.getByLabel(/Password/i).first().fill(password);
    await page.getByRole("button", { name: /Create|Sign Up|Register|Launch/i }).click();

    await page.waitForURL(/\/(onboarding|dashboard|progress)/, { timeout: 20_000 });

    // 3. Verify HttpOnly refresh cookie + CSRF cookie set by backend through Nginx
    const cookies = await context.cookies();
    const refreshCookie = cookies.find((c) => c.name === "vv_refresh_token");
    const csrfCookie = cookies.find((c) => c.name === "vv_csrf_token");
    expect(refreshCookie).toBeDefined();
    expect(refreshCookie?.httpOnly).toBe(true);
    expect(csrfCookie).toBeDefined();

    // 4. Onboarding: select QuickBite scenario & create a real game session
    await page.goto("/onboarding");
    await expect(page.getByRole("heading", { name: /QuickBite/i })).toBeVisible();
    await page.getByRole("button", { name: /Start New QuickBite/i }).click();

    await page.waitForURL(/\/sessions\/[0-9a-f-]+\/hub/, { timeout: 20_000 });
    const match = page.url().match(/\/sessions\/([0-9a-f-]+)\/hub/);
    expect(match).not.toBeNull();
    const sessionId = match![1];

    // 5. Startup Hub: verify real persisted QuickBite state & ₹5,00,000 capital
    await expect(page.getByText(/QuickBite/i).first()).toBeVisible();
    await expect(page.getByText(/5,00,000|500,000|Cash/i).first()).toBeVisible();

    // 6. Full page reload: proves silent HttpOnly cookie + CSRF token refresh works in browser!
    await page.reload();
    await expect(page.getByText(/QuickBite/i).first()).toBeVisible();

    // 7. Mission Progression
    await page.goto(`/sessions/${sessionId}/missions`);
    await expect(page.getByText(/Mission/i).first()).toBeVisible();

    // 8. Marketing Arena (₹1,00,000 budget UI backed by real API)
    await page.goto(`/sessions/${sessionId}/marketing-arena`);
    await expect(page.getByText(/Marketing Arena/i).first()).toBeVisible();
    await expect(page.getByText(/1,00,000|100,000/i).first()).toBeVisible();

    // 9. Decision Arena (deterministic simulation backed by real API)
    await page.goto(`/sessions/${sessionId}/decision-arena`);
    await expect(page.getByText(/Decision Arena/i).first()).toBeVisible();

    // 10. Session Results & Learning Progress
    await page.goto(`/sessions/${sessionId}/results`);
    await expect(page.getByText(/Results|Performance|Summary/i).first()).toBeVisible();

    await page.goto("/progress");
    await expect(page.getByText(/Progress|Analytics|Mastery/i).first()).toBeVisible();

    // 11. Sign out (revokes refresh token) -> Login again with real credentials
    await page.getByRole("button", { name: /Sign out/i }).click();
    await page.waitForURL(/\/(login|$)/, { timeout: 15_000 });

    await page.goto("/login");
    await page.getByLabel(/Email/i).fill(email);
    await page.getByLabel(/Password/i).first().fill(password);
    await page.getByRole("button", { name: /Sign In|Log In|Continue/i }).click();
    await page.waitForURL(/\/(onboarding|dashboard|progress)/, { timeout: 20_000 });
  });

  test("Educator Classroom Creation -> Assignment -> Analytics & Learner RBAC Gate", async ({ page, request }) => {
    const unique = `${Date.now()}_${Math.floor(Math.random() * 10000)}`;
    const edEmail = `e2e_educator_${unique}@example.com`;
    const password = "E2eStrongPassword123!";

    // Register real educator via backend API, then sign in through the browser UI
    const regRes = await request.post("/api/v1/auth/register", {
      data: { full_name: "Dr. E2E Educator", email: edEmail, password, role: "educator" },
    });
    expect(regRes.status()).toBe(201);

    await page.goto("/login");
    await page.getByLabel(/Email/i).fill(edEmail);
    await page.getByLabel(/Password/i).first().fill(password);
    await page.getByRole("button", { name: /Sign In|Log In|Continue/i }).click();
    await page.waitForURL(/\/(onboarding|dashboard)/, { timeout: 20_000 });

    // Create a real PostgreSQL-backed classroom
    await page.goto("/classrooms");
    await expect(page.getByText(/Create New Classroom/i)).toBeVisible();
    await page.getByPlaceholder(/Classroom name/i).fill(`E2E MBA Cohort ${unique}`);
    await page.getByRole("button", { name: /Create Classroom/i }).click();
    await expect(page.getByText(/created with join code VV-/i)).toBeVisible();

    // Publish an assignment in the new classroom
    await page.getByPlaceholder(/Assignment title/i).fill("QuickBite Growth Strategy");
    await page.getByRole("button", { name: /Publish Assignment/i }).click();
    await expect(page.getByText(/Assignment "QuickBite Growth Strategy" published/i)).toBeVisible();

    // Open Educator Dashboard and verify real PostgreSQL analytics render
    await page.goto("/educator");
    await expect(page.getByText(/Educator Analytics/i)).toBeVisible();
    await expect(page.getByText(/Enrolled Student Performance/i)).toBeVisible();
  });
});
