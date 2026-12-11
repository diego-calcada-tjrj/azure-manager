import * as fs from 'node:fs';
import { expect, type Page, type TestInfo } from '@playwright/test';
import { ApplicationPage } from '../pages/application.page.js';
import { SettingsPage } from '../pages/settings.page.js';

const loginTimeout = 10 * 60 * 1_000;

export async function ensureBoardsAccess(page: Page, app: ApplicationPage, testInfo: TestInfo): Promise<void> {
  const state = await app.connectionState();
  if (state === 'login_required') {
    testInfo.setTimeout(11 * 60 * 1_000);
    await performInteractiveLogin(page, app);
  }
  else if (state !== 'connected') {
    const label = await page.locator('#connection-title').textContent();
    throw new Error(`O Azure Boards não autorizou a sessão de teste. Estado: ${state ?? 'indisponível'}; ${label ?? ''}`);
  }
  await expect(page.locator('#connection-bar')).toHaveAttribute('data-state', 'connected', { timeout: 120_000 });
}

async function performInteractiveLogin(page: Page, app: ApplicationPage): Promise<void> {
  const authorizationFile = process.env.PLAYWRIGHT_AUTH_URL_FILE;
  if (!authorizationFile) throw new Error('O arquivo temporário do fluxo de autenticação não foi configurado.');

  const settings = new SettingsPage(page, app);
  await settings.open();
  await settings.startMicrosoftLogin();
  await expect.poll(() => {
    try { return fs.readFileSync(authorizationFile, 'utf8').trim(); }
    catch { return ''; }
  }, { timeout: 90_000, message: 'Aguardando o Azure CLI iniciar a autenticação.' }).toMatch(/^https:\/\//i);

  const authorizationUrl = fs.readFileSync(authorizationFile, 'utf8').trim();
  if (new URL(authorizationUrl).protocol !== 'https:') throw new Error('O Azure CLI retornou um endereço de autenticação inválido.');

  console.log('Conclua o login e o MFA na aba Microsoft do Chromium.');
  const signInPage = await page.context().newPage();
  try {
    await signInPage.goto(authorizationUrl);
    await expect.poll(async () => {
      const auth = await page.evaluate(async () => {
        const response = await fetch('/api/status', { cache: 'no-store' });
        return (await response.json()).auth;
      }) as { running: boolean; success: boolean | null };
      if (auth.running) return 'running';
      if (auth.success === true) return 'success';
      if (auth.success === false) return 'failed';
      return 'waiting';
    }, {
      timeout: loginTimeout,
      intervals: [1_000, 2_500, 5_000],
      message: 'Conclua o login e o MFA solicitado pelo Azure CLI.',
    }).toBe('success');
  } finally {
    await signInPage.close();
  }
}
