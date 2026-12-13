import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
    testDir: "./tests/e2e",

    fullyParallel: false,
    workers: 1,

    forbidOnly: Boolean(process.env.CI),
    retries: 0,

    timeout: 30_000,

    reporter: [
        ["list"],
        ["html", { open: "never" }],
    ],

    use: {
        baseURL: "http://localhost:3100",
        trace: "retain-on-failure",
        screenshot: "only-on-failure",
    },

    projects: [
        {
            name: "chromium",
            use: {
                ...devices["Desktop Chrome"],
            },
        },
    ],

    webServer: [
        {
            command: "node tests/e2e/mock-backend.mjs",
            url: "http://127.0.0.1:8101/health",
            reuseExistingServer: false,
            timeout: 30_000,
        },

        {
            command: "npm run dev -- --port 3100",
            url: "http://localhost:3100",
            reuseExistingServer: false,
            timeout: 120_000,

            env: {
                BACKEND_URL: "http://127.0.0.1:8101",
                APP_ORIGIN: "http://localhost:3100",
            },
        },
    ],
});