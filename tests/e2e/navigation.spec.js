const { test, expect } = require('@playwright/test');

const emptyConfig = {
  organization: '',
  project: '',
  team: '',
  area: 'eproc\\eproc\\DIDEP',
  pbi_type: 'Product Backlog Item',
  task_type: 'Task',
  history_sprints: 3,
  recurrence_threshold: 2,
  early_sprint_days: 3,
};

test.beforeEach(async ({ page }) => {
  // Keep the browser tests independent from Azure CLI, credentials, and config.json.
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    let response;

    if (path === '/api/status') {
      response = {
        az_available: true,
        config: emptyConfig,
        auth: { running: false, output: '', success: null },
      };
    } else if (path === '/api/commands') {
      response = { commands: [] };
    } else if (path === '/api/commands/clear') {
      response = { cleared: true };
    } else {
      response = {
        state: 'configure',
        detail: 'Informe organização, projeto e equipe em Configurações.',
      };
    }

    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(response),
    });
  });

  await page.goto('/');
});

test('abre a tela Sprint atual pelo menu', async ({ page }) => {
  const menuItem = page.locator('nav').getByRole('button', { name: 'Sprint atual', exact: true });
  await menuItem.click();

  await expect(page.locator('#page-current')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Sprint atual' })).toBeVisible();
  await expect(menuItem).toHaveAttribute('aria-current', 'page');
});

test('abre Criar novo planejamento pelo menu', async ({ page }) => {
  const menuItem = page.locator('nav').getByRole('button', { name: 'Criar novo planejamento', exact: true });
  await menuItem.click();

  await expect(page.locator('#page-planning')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Criar novo planejamento' })).toBeVisible();
  await expect(menuItem).toHaveAttribute('aria-current', 'page');
});

test('abre Configurações pelo menu', async ({ page }) => {
  const menuItem = page.locator('nav').getByRole('button', { name: 'Configurações', exact: true });
  await menuItem.click();

  await expect(page.locator('#page-settings')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Configurações' })).toBeVisible();
  await expect(menuItem).toHaveAttribute('aria-current', 'page');
});
