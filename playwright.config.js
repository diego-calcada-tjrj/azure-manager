const { defineConfig } = require('@playwright/test');
const python = process.platform === 'win32' ? 'python' : 'python3';
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const port = Number(process.env.PLAYWRIGHT_PORT || 8767);
const temporaryDir = fs.mkdtempSync(path.join(os.tmpdir(), 'azure-planner-playwright-'));
const temporaryConfig = path.join(temporaryDir, 'config.json');
const sourceConfig = process.env.PLAYWRIGHT_SOURCE_CONFIG || path.join(__dirname, 'config.json');
const authUrlFile = process.env.PLAYWRIGHT_AUTH_URL_FILE || path.join(temporaryDir, 'authorization-url.txt');
const browserBridge = path.join(temporaryDir, 'playwright-browser.sh');

if (fs.existsSync(sourceConfig)) fs.copyFileSync(sourceConfig, temporaryConfig);
fs.writeFileSync(browserBridge, '#!/bin/sh\nprintf "%s" "$1" > "$AZURE_PLANNER_AUTH_URL_FILE"\n');
fs.chmodSync(browserBridge, 0o755);
process.env.PLAYWRIGHT_AUTH_URL_FILE = authUrlFile;
process.on('exit', () => fs.rmSync(temporaryDir, { recursive: true, force: true }));

const serverEnv = {
  AZURE_PLANNER_NO_BROWSER: '1',
  AZURE_PLANNER_PORT: String(port),
  AZURE_PLANNER_CONFIG_FILE: temporaryConfig,
};

serverEnv.BROWSER = browserBridge;
serverEnv.AZURE_PLANNER_AUTH_URL_FILE = authUrlFile;

module.exports = defineConfig({
  testDir: './tests/e2e',
  fullyParallel: false,
  workers: 1,
  reporter: [
    ['list'],
    ['html', { open: process.env.CI ? 'never' : 'always' }],
    ['allure-playwright', { resultsDir: 'allure-results' }],
    ['junit', { outputFile: 'test-results/junit.xml' }],
  ],
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    browserName: 'chromium',
    headless: false,
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
    trace: 'retain-on-failure',
  },
  webServer: {
    command: `${python} app.py`,
    url: `http://127.0.0.1:${port}`,
    env: serverEnv,
    reuseExistingServer: false,
    timeout: 30_000,
  },
});
