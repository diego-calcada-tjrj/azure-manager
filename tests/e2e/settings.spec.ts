import { test, expect } from '../fixtures/application.fixture.js';
import { SettingsPage } from '../pages/settings.page.js';

test('persiste a preferência de tema no contexto isolado do navegador', async ({ connectedApp, page }) => {
  const settings = new SettingsPage(page, connectedApp);
  await settings.open();
  const darkTheme = page.getByRole('checkbox', { name: /Usar tema escuro/ });
  await darkTheme.setChecked(true);
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await darkTheme.setChecked(false);
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
});

test('salva as configurações locais sem alterar work items do Azure', async ({ connectedApp, page }) => {
  const settings = new SettingsPage(page, connectedApp);
  await settings.open();
  await page.getByRole('button', { name: 'Salvar configurações' }).click();
  await expect(page.locator('#settings-status')).toHaveText('Configurações salvas.');
});
