const { defineConfig } = require('@playwright/test');
const python = process.platform === 'win32' ? 'python' : 'python3';

module.exports = defineConfig({
  testDir: './tests/e2e',
  fullyParallel: true,
  reporter: [
    ['list'],
    ['html', { open: 'always' }],
  ],
  use: {
    baseURL: 'http://127.0.0.1:8765',
    browserName: 'chromium',
    trace: 'on-first-retry',
  },
  webServer: {
    command: `${python} app.py`,
    url: 'http://127.0.0.1:8765',
    env: { AZURE_PLANNER_NO_BROWSER: '1' },
    reuseExistingServer: !process.env.CI,
    timeout: 30_000,
  },
});
