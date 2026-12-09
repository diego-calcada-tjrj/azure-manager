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

async function openSettingsAndMockLogin(page, outcome) {
  let loginStarted = false;
  let loginStatusPolls = 0;

  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    let status = 200;
    let response;

    if (path === '/api/status') {
      let auth = { running: false, output: '', success: null };
      if (loginStarted) {
        loginStatusPolls += 1;
        if (loginStatusPolls === 1) {
          auth = { running: true, output: 'Aguardando autenticação no navegador…', success: null };
        } else if (outcome === 'blocked') {
          auth = { running: false, output: 'Erro 53003: política de acesso bloqueou o login.', success: false };
        } else {
          auth = { running: false, output: 'Login concluído.', success: true };
        }
      }
      response = { az_available: true, config: emptyConfig, auth };
    } else if (path === '/api/login') {
      if (outcome === 'request-error') {
        status = 400;
        response = { error: 'Azure CLI não encontrado neste ambiente.' };
      } else {
        loginStarted = true;
        response = { message: 'Login iniciado.' };
      }
    } else if (path === '/api/commands') {
      response = { commands: [] };
    } else if (path === '/api/commands/clear') {
      response = { cleared: true };
    } else if (path === '/api/connection') {
      response = { state: 'connected', detail: 'Acesso validado no teste.' };
    } else {
      response = { state: 'configure', detail: 'Configure o acesso.' };
    }

    await route.fulfill({
      status,
      contentType: 'application/json',
      body: JSON.stringify(response),
    });
  });

  await page.goto('/');
  await page.locator('nav').getByRole('button', { name: 'Configurações', exact: true }).click();
  await page.getByRole('button', { name: 'Entrar com Microsoft' }).click();
}

test('mostra o estado em andamento e conclui o login', async ({ page }) => {
  await openSettingsAndMockLogin(page, 'success');

  await expect(page.locator('#auth-box')).toBeVisible();
  await expect(page.locator('#auth-output')).toContainText('Aguardando autenticação', { timeout: 5_000 });
  await expect(page.locator('#settings-status')).toContainText('Login concluído', { timeout: 6_000 });
  await expect(page.locator('#connection-title')).toHaveText('Conectado ao Azure Boards');
});

test('exibe o bloqueio de política quando o login é negado', async ({ page }) => {
  await openSettingsAndMockLogin(page, 'blocked');

  await expect(page.locator('#connection-title')).toHaveText('Login bloqueado pela organização', { timeout: 6_000 });
  await expect(page.locator('#settings-status')).toContainText('bloqueado pela política');
  await expect(page.locator('#auth-output')).toContainText('53003');
});

test('mostra o erro quando não consegue iniciar o login', async ({ page }) => {
  await openSettingsAndMockLogin(page, 'request-error');

  await expect(page.locator('#settings-status')).toHaveText('Azure CLI não encontrado neste ambiente.');
  await expect(page.locator('#connection-title')).toHaveText('Não foi possível verificar o acesso');
});
