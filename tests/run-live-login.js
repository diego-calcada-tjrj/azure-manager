const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const projectRoot = path.resolve(__dirname, '..');
const sourceConfig = path.join(projectRoot, 'config.json');
const temporaryConfig = path.join(os.tmpdir(), `azure-planner-playwright-${process.pid}.json`);
const playwrightCli = require.resolve('@playwright/test/cli');

try {
  if (fs.existsSync(sourceConfig)) fs.copyFileSync(sourceConfig, temporaryConfig);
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
      PLAYWRIGHT_TEST_CONFIG: temporaryConfig,
    },
    stdio: 'inherit',
  });

  if (result.error) throw result.error;
  process.exitCode = result.status ?? 1;
} finally {
  if (fs.existsSync(temporaryConfig)) fs.unlinkSync(temporaryConfig);
}
