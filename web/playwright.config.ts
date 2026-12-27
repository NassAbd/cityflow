import { defineConfig } from '@playwright/test'

const baseURL = 'http://127.0.0.1:8765'

export default defineConfig({
  testDir: './e2e',
  workers: 1,
  use: {
    baseURL,
    channel: 'chrome',
    locale: 'fr-FR',
    timezoneId: 'Europe/Paris',
  },
  webServer: {
    command:
      'cd .. && uv run --locked --offline uvicorn src.api:app --host 127.0.0.1 --port 8765',
    url: baseURL,
    env: { NEBIUS_API_KEY: '', TAVILY_API_KEY: '' },
  },
})
