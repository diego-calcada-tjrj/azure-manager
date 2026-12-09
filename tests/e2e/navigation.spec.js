const { test, expect } = require('@playwright/test');

test('acessa as telas pelo menu usando a aplicação e a API reais', async ({ page }) => {
  await page.goto('/');

  const current = page.locator('nav').getByRole('button', { name: 'Sprint atual', exact: true });
  await expect(page.locator('#page-current')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Sprint atual' })).toBeVisible();
  await expect(page.locator('#current-summary')).toBeVisible({ timeout: 60_000 });
  await expect(page.locator('#current-status')).toContainText('Consulta concluída.');

  const planning = page.locator('nav').getByRole('button', { name: 'Criar novo planejamento', exact: true });
  await planning.click();
  await expect(page.locator('#page-planning')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Criar novo planejamento' })).toBeVisible();
  await expect(planning).toHaveAttribute('aria-current', 'page');

  const settings = page.locator('nav').getByRole('button', { name: 'Configurações', exact: true });
  await settings.click();
  await expect(page.locator('#page-settings')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Configurações' })).toBeVisible();
  await expect(settings).toHaveAttribute('aria-current', 'page');

  await current.click();
  await expect(page.locator('#page-current')).toBeVisible();
  await expect(current).toHaveAttribute('aria-current', 'page');
});
