const { test, expect } = require('@playwright/test');

test.skip(
  process.env.PLAYWRIGHT_LIVE_LOGIN !== '1',
  'Execute npm run test:e2e:login para autenticar no Azure interativamente.'
);

test('permite concluir o login real do Azure CLI com MFA', async ({ page }) => {
  test.setTimeout(10 * 60 * 1000);

  // Só o login é real. As consultas ao Boards são simuladas para evitar qualquer escrita/leitura externa.
  await page.route('**/api/connection', route => route.fulfill({
    contentType: 'application/json',
    body: JSON.stringify({ state: 'connected', detail: 'Consulta do Boards omitida no teste de autenticação.' }),
  }));
  await page.route('**/api/current', route => route.fulfill({
    contentType: 'application/json',
    body: JSON.stringify({
      sprint: { name: 'Sprint de teste', start: '2026-01-01', finish: null },
      items: [],
      area: 'Área de teste',
    }),
  }));

  await page.goto('/');
  const initial = await page.evaluate(async () => (await fetch('/api/status')).json());
  test.skip(!initial.az_available, 'Instale o Azure CLI para executar o login real.');
  test.skip(
    !initial.config.organization || !initial.config.project || !initial.config.team,
    'Preencha organização, projeto e equipe em Configurações antes do teste real.'
  );

  await page.locator('nav').getByRole('button', { name: 'Configurações', exact: true }).click();
  await page.getByRole('button', { name: 'Entrar com Microsoft' }).click();

  const output = page.locator('#auth-output');
  await expect(output).toContainText(/\/(?:device|devicelogin)/i, { timeout: 90_000 });
  await expect.poll(async () => (await output.textContent()) || '', { timeout: 90_000 })
    .toMatch(/\bcode\s+[A-Z0-9-]{6,}\b/i);

  const cliOutput = await output.textContent();
  const deviceCode = cliOutput.match(/\bcode\s+([A-Z0-9-]{6,})\b/i)?.[1];
  const deviceUrl = cliOutput.match(/https:\/\/(?:microsoft\.com\/devicelogin|aka\.ms\/devicelogin|login\.microsoft\.com\/device)/i)?.[0]
    || 'https://microsoft.com/devicelogin';
  expect(deviceCode).toBeTruthy();

  // A segunda aba pertence ao Chromium do Playwright; o usuário conclui senha e MFA nela.
  const signInPage = await page.context().newPage();
  await signInPage.goto(deviceUrl);
  const codeInput = signInPage.locator('input[type="text"]').first();
  await expect(codeInput).toBeVisible({ timeout: 60_000 });
  await codeInput.fill(deviceCode);
  await signInPage.getByRole('button', { name: /next|continue/i }).first().click();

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
  await expect(page.locator('#connection-title')).toHaveText('Conectado ao Azure Boards');
  await signInPage.close();
});
