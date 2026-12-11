import * as fs from 'node:fs';
import { test, expect } from '../fixtures/app.fixture.js';
import { readRuntimeConfig } from '../data/runtime-config.js';

test('valida o acesso real ao Boards e autentica se necessário', async ({ page, app }) => {
  test.setTimeout(10 * 60 * 1000);

  await app.open();
  const initial = await page.evaluate(async () => (await fetch('/api/status')).json());
  expect(initial.az_available, 'Azure CLI precisa estar instalado.').toBe(true);
  readRuntimeConfig(initial);

  const connection = page.locator('#connection-bar');
  await expect.poll(() => connection.getAttribute('data-state'), {
    timeout: 90_000,
    message: 'Aguardando a validação real do Azure Boards.',
  }).not.toBe('checking');

  if (await connection.getAttribute('data-state') === 'login_required') {
    await page.locator('nav').getByRole('button', { name: 'Configurações', exact: true }).click();
    await page.getByRole('button', { name: 'Entrar com Microsoft' }).click();
    await expect(page.locator('#auth-box')).toBeVisible();

    const authUrlFile = process.env.PLAYWRIGHT_AUTH_URL_FILE;
    if (!authUrlFile) throw new Error('PLAYWRIGHT_AUTH_URL_FILE não foi configurado.');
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
    console.log('Conclua o login e o MFA na aba Microsoft do Chromium.');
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

    await signInPage.close();
  }

  await expect(connection).toHaveAttribute('data-state', 'connected', { timeout: 90_000 });
  await expect(page.locator('#connection-title')).toHaveText(/^Conectado ao Azure Boards · .+$/);
});
