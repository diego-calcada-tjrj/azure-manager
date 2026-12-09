const { spawnSync } = require('node:child_process');
const path = require('node:path');

const projectRoot = path.resolve(__dirname, '..');
const playwrightCli = require.resolve('@playwright/test/cli');

const result = spawnSync(process.execPath, [
  playwrightCli,
  'test',
  'tests/e2e/login-live.spec.js',
  '--headed',
  '--workers=1',
], {
  cwd: projectRoot,
  env: { ...process.env, PLAYWRIGHT_LIVE_LOGIN: '1' },
  stdio: 'inherit',
});

if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
