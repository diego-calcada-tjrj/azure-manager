import { test, expect } from '../fixtures/application.fixture.js';

test('reutiliza a sessão do Azure CLI ou aguarda autenticação interativa e MFA', async ({ connectedApp, page, runtimeConfig }) => {
  test.setTimeout(11 * 60 * 1_000);
  expect(connectedApp).toBeTruthy();
  expect(runtimeConfig.organization).toBeTruthy();
  await expect(page.locator('#connection-bar')).toHaveAttribute('data-state', 'connected', { timeout: 120_000 });
  await expect(page.locator('#connection-title')).toHaveText(/^Conectado ao Azure Boards · .+$/);
});
