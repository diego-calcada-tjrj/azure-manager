const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const projectRoot = path.resolve(__dirname, '..');
const playwrightCli = require.resolve('@playwright/test/cli');
const authUrlFile = path.join(os.tmpdir(), `azure-planner-auth-url-${process.pid}.txt`);
if (fs.existsSync(authUrlFile)) fs.unlinkSync(authUrlFile);

try {
  const result = spawnSync(process.execPath, [
    playwrightCli,
    'test',
    'tests/e2e/login-live.spec.js',
    '--headed',
    '--workers=1',
  ], {
    cwd: projectRoot,
    env: {
      ...process.env,
      PLAYWRIGHT_LIVE_LOGIN: '1',
      PLAYWRIGHT_AUTH_URL_FILE: authUrlFile,
    },
    stdio: 'inherit',
  });

  if (result.error) throw result.error;
  process.exitCode = result.status ?? 1;
} finally {
  if (fs.existsSync(authUrlFile)) fs.unlinkSync(authUrlFile);
}
