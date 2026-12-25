import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "e2e",
  use: {
    baseURL: "http://localhost:4173",
    ...devices["Desktop Chrome"],
    viewport: { width: 1440, height: 900 },
  },
  // The production build, as nginx serves it; the API is mocked in the browser, so none runs.
  webServer: {
    command: "npm run build && npx vite preview --port 4173 --strictPort",
    url: "http://localhost:4173",
    // Nothing runs on this port in CI; locally, a preview already open is simply used.
    reuseExistingServer: true,
  },
});
