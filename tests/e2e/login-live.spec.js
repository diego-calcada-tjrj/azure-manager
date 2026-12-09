const fs = require('node:fs');
const { test, expect } = require('@playwright/test');

test.skip(
  process.env.PLAYWRIGHT_LIVE_LOGIN !== '1',
  'Execute npm run test:e2e:login para concluir o login real no navegador.'
);

test('conclui o login real do Azure CLI com o navegador do Playwright', async ({ page }) => {
  test.setTimeout(10 * 60 * 1000);

  await page.goto('/');
  const initial = await page.evaluate(async () => (await fetch('/api/status')).json());
  test.skip(!initial.az_available, 'Instale o Azure CLI para executar o login real.');
  test.skip(
    !initial.config.organization || !initial.config.project || !initial.config.team,
    'Preencha organização, projeto e equipe em Configurações antes do teste real.'
  );

  await page.locator('nav').getByRole('button', { name: 'Configurações', exact: true }).click();
  await page.getByRole('button', { name: 'Entrar com Microsoft' }).click();
  await expect(page.locator('#auth-box')).toBeVisible();

  const authUrlFile = process.env.PLAYWRIGHT_AUTH_URL_FILE;
  expect(authUrlFile).toBeTruthy();
  await expect.poll(() => {
    try {
      return fs.readFileSync(authUrlFile, 'utf8').trim();
    } catch {
      return '';
    }
  }, {
    timeout: 90_000,
    message: 'Aguardando o Azure CLI iniciar o fluxo de autenticação no navegador.',
  }).toMatch(/^https:\/\//i);

  const authorizationUrl = fs.readFileSync(authUrlFile, 'utf8').trim();
  expect(new URL(authorizationUrl).protocol).toBe('https:');

  // Abre a URL de autorização real gerada pelo Azure CLI no Chromium do Playwright.
  console.log('A URL de autorização real abriu no Chromium. Conclua nela o login e o MFA.');
  const signInPage = await page.context().newPage();
  await signInPage.goto(authorizationUrl);

  await expect.poll(async () => page.evaluate(async () => {
    const { auth } = await (await fetch('/api/status')).json();
    if (auth.running) return 'running';
    if (auth.success === true) return 'success';
    if (auth.success === false) return 'failed';
    return 'not-started';
  }), {
    timeout: 10 * 60 * 1000,
    intervals: [1_000, 2_500, 5_000],
    message: 'Conclua o login e a verificação MFA na aba Microsoft do Chromium.',
  }).toBe('success');

  await expect(page.locator('#settings-status')).toContainText('Login concluído');
  await signInPage.close();
});
