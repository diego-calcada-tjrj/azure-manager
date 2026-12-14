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

test('salva a duração padrão da Sprint em dias ou semanas', async ({ connectedApp, page }) => {
  const settings = new SettingsPage(page, connectedApp);
  await settings.open();
  const duration = page.getByLabel('Duração padrão da Sprint');
  const original = await duration.inputValue();
  await expect(page.getByText(/dias.*30d.*semanas.*4w/i)).toBeVisible();

  await duration.fill('4 w');
  await page.getByRole('button', { name: 'Salvar configurações' }).click();
  await expect(page.locator('#settings-status')).toHaveText('Configurações salvas.');
  await expect(duration).toHaveValue('4w');

  await page.reload();
  await settings.open();
  await expect(page.getByLabel('Duração padrão da Sprint')).toHaveValue('4w');

  await page.getByLabel('Duração padrão da Sprint').fill(original);
  await page.getByRole('button', { name: 'Salvar configurações' }).click();
  await expect(page.locator('#settings-status')).toHaveText('Configurações salvas.');
});

test('salva o código IBGE da cidade para sugestões de feriados', async ({ connectedApp, page }) => {
  const settings = new SettingsPage(page, connectedApp);
  await settings.open();
  const cityCode = page.getByLabel('Código IBGE da cidade');
  const original = await cityCode.inputValue();

  await cityCode.fill('3550308');
  await page.getByRole('button', { name: 'Salvar configurações' }).click();
  await expect(page.locator('#settings-status')).toHaveText('Configurações salvas.');
  await expect(cityCode).toHaveValue('3550308');

  await page.reload();
  await settings.open();
  await expect(page.getByLabel('Código IBGE da cidade')).toHaveValue('3550308');
  await page.getByLabel('Código IBGE da cidade').fill(original);
  await page.getByRole('button', { name: 'Salvar configurações' }).click();
  await expect(page.locator('#settings-status')).toHaveText('Configurações salvas.');
});

test('não devolve o token da Feriados API à interface após salvá-lo', async ({ connectedApp, page }) => {
  const settings = new SettingsPage(page, connectedApp);
  await settings.open();
  const tokenField = page.getByLabel('Token da Feriados API');
  await tokenField.fill('token-de-teste-local');
  await page.getByRole('button', { name: 'Salvar configurações' }).click();
  await expect(page.locator('#settings-status')).toHaveText('Configurações salvas.');
  await expect(tokenField).toHaveValue('');
  await expect(tokenField).toHaveAttribute('placeholder', 'Token salvo. Deixe vazio para manter.');

  const status = await page.evaluate(async () => (await fetch('/api/status')).json());
  expect(status.config.feriados_api_configured).toBe(true);
  expect(status.config).not.toHaveProperty('feriados_api_token');

  await page.getByRole('button', { name: 'Remover token salvo' }).click();
  await expect(page.locator('#settings-status')).toHaveText('Token removido.');
  await expect(tokenField).toHaveAttribute('placeholder', 'Token da API');
});
