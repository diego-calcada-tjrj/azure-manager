const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const projectRoot = path.resolve(__dirname, '..');
const authUrlFile = path.join(os.tmpdir(), `azure-planner-auth-url-${process.pid}.txt`);

if (!process.env.PLAYWRIGHT_NON_PROD_ORGANIZATION || !process.env.PLAYWRIGHT_NON_PROD_PROJECT) {
  console.error('Execução bloqueada: informe PLAYWRIGHT_NON_PROD_ORGANIZATION e PLAYWRIGHT_NON_PROD_PROJECT do ambiente de teste.');
  process.exit(2);
}

const playwrightCli = require.resolve('@playwright/test/cli');
try {
  const result = spawnSync(process.execPath, [playwrightCli, 'test', '--headed', '--workers=1', ...process.argv.slice(2)], {
    cwd: projectRoot,
    env: { ...process.env, PLAYWRIGHT_AUTH_URL_FILE: authUrlFile },
    stdio: 'inherit',
  });
  if (result.error) throw result.error;
  process.exitCode = result.status ?? 1;
} catch (error) {
  console.error('Não foi possível iniciar o Playwright E2E.', error);
  process.exitCode = 1;
} finally {
  fs.rmSync(authUrlFile, { force: true });
}
