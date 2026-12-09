const { defineConfig } = require('@playwright/test');
const python = process.platform === 'win32' ? 'python' : 'python3';
const liveLogin = process.env.PLAYWRIGHT_LIVE_LOGIN === '1';
const port = liveLogin ? 8766 : 8765;
const serverEnv = { AZURE_PLANNER_NO_BROWSER: '1', AZURE_PLANNER_PORT: String(port) };

if (liveLogin) {
  serverEnv.AZURE_PLANNER_LOGIN_USE_DEVICE_CODE = '1';
  serverEnv.AZURE_PLANNER_CONFIG_FILE = process.env.PLAYWRIGHT_TEST_CONFIG;
}

module.exports = defineConfig({
  testDir: './tests/e2e',
  fullyParallel: true,
  reporter: [
    ['list'],
    ['html', { open: 'always' }],
  ],
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    browserName: 'chromium',
    trace: 'on-first-retry',
  },
  webServer: {
    command: `${python} app.py`,
    url: `http://127.0.0.1:${port}`,
    env: serverEnv,
    reuseExistingServer: !liveLogin && !process.env.CI,
    timeout: 30_000,
  },
});
