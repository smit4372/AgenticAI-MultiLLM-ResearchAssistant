import {
    test,
    expect,
    type Page,
} from "@playwright/test";

import { randomUUID } from "node:crypto";
import { readFile } from "node:fs/promises";

const PASSWORD = "TestPassword123!";

async function registerAndLogin(page: Page) {
    const email = `test-${randomUUID()}@example.com`;

    await page.goto("/register");

    await page.getByLabel("Email address").fill(email);

    await page.getByLabel("Password", {
        exact: true,
    }).fill(PASSWORD);

    await page.getByRole("button", {
        name: "Create account",
        exact: true,
    }).click();

    await expect(page).toHaveURL(
        /\/login\?registered=1/,
    );

    await page.getByLabel("Email address").fill(email);

    await page.getByLabel("Password", {
        exact: true,
    }).fill(PASSWORD);

    await page.getByRole("button", {
        name: "Sign in",
        exact: true,
    }).click();

    await expect(page).toHaveURL(/\/dashboard$/);

    await expect(
        page.getByRole("heading", {
            name: "What would you like to explore?",
        }),
    ).toBeVisible();

    return email;
}

test("landing page navigation", async ({ page }) => {
    await page.goto("/");

    await expect(
        page.getByRole("heading", { level: 1 }),
    ).toContainText("Comprehensive research.");

    await page.getByRole("link", {
        name: "Sign in",
        exact: true,
    }).click();

    await expect(page).toHaveURL(/\/login$/);

    await expect(
        page.getByRole("heading", {
            name: "Welcome back",
        }),
    ).toBeVisible();
});

test("unauthenticated dashboard redirects to login", async ({
    page,
}) => {
    await page.goto("/dashboard");

    await expect(page).toHaveURL(/\/login$/);
});

test("registration, login and session persistence", async ({
    page,
    context,
}) => {
    const email = await registerAndLogin(page);

    const cookies = await context.cookies();

    const session = cookies.find(
        (cookie) =>
            cookie.name === "autoresearch_session",
    );

    expect(session).toBeDefined();
    expect(session?.httpOnly).toBe(true);
    expect(session?.sameSite).toBe("Lax");

    await page.reload();

    await expect(
        page.getByText(email, { exact: true }),
    ).toBeVisible();

    await expect(page).toHaveURL(/\/dashboard$/);
});

test("invalid credentials display an error", async ({
    page,
}) => {
    await page.goto("/login");

    await page.getByLabel("Email address").fill(
        "unknown@example.com",
    );

    await page.getByLabel("Password", {
        exact: true,
    }).fill("IncorrectPassword123!");

    await page.getByRole("button", {
        name: "Sign in",
        exact: true,
    }).click();

    await expect(
        page.getByRole("alert").filter({
            hasText: "Invalid email or password",
        }),
    ).toBeVisible();
});

test("logout clears the authenticated session", async ({
    page,
    context,
}) => {
    await registerAndLogin(page);

    await page.getByRole("button", {
        name: "Sign out",
        exact: true,
    }).click();

    await expect(page).toHaveURL(/\/login$/);

    const cookies = await context.cookies();

    expect(
        cookies.some(
            (cookie) =>
                cookie.name === "autoresearch_session",
        ),
    ).toBe(false);

    await page.goto("/dashboard");

    await expect(page).toHaveURL(/\/login$/);
});

test("research submission, polling and report download", async ({
    page,
}) => {
    await registerAndLogin(page);

    const question =
        "Explain distributed message brokers.";

    await page.getByLabel("Research question").fill(
        question,
    );

    await page.getByRole("button", {
        name: "Start research",
        exact: true,
    }).click();

    await expect(
        page.getByRole("heading", {
            name: question,
            exact: true,
        }),
    ).toBeVisible();

    await expect(
        page.getByRole("link", {
            name: "View report",
        }),
    ).toBeVisible({ timeout: 15_000 });

    await page.getByRole("link", {
        name: "View report",
    }).click();

    await expect(
        page.getByRole("heading", {
            name: "Executive Summary",
        }),
    ).toBeVisible();

    await expect(
        page.getByText(
            "This is a deterministic test report.",
        ),
    ).toBeVisible();

    await expect(
        page.getByRole("link", {
            name: "Example source",
        }),
    ).toHaveAttribute(
        "href",
        "https://example.com",
    );

    const downloadPromise =
        page.waitForEvent("download");

    await page.getByRole("button", {
        name: "Download Markdown",
    }).click();

    const download = await downloadPromise;

    expect(
        download.suggestedFilename(),
    ).toMatch(/^autoresearch-.*\.md$/);

    const path = await download.path();

    expect(path).not.toBeNull();

    const contents = await readFile(path!, "utf8");

    expect(contents).toContain(
        "# Test research report",
    );
});

test("cross-origin mutations are rejected", async ({
    request,
}) => {
    const response = await request.post(
        "/api/auth/login",
        {
            headers: {
                Origin: "https://untrusted.example",
            },

            data: {
                email: "test@example.com",
                password: PASSWORD,
            },
        },
    );

    expect(response.status()).toBe(403);
});

test("mobile workspace has no horizontal overflow", async ({
    page,
}) => {
    await page.setViewportSize({
        width: 400,
        height: 871,
    });

    await registerAndLogin(page);

    await expect(
        page.getByRole("navigation", {
            name: "Mobile workspace navigation",
        }),
    ).toBeVisible();

    const hasOverflow = await page.evaluate(
        () =>
            document.documentElement.scrollWidth >
            window.innerWidth,
    );

    expect(hasOverflow).toBe(false);
});