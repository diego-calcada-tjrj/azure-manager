import { test, expect } from '../fixtures/app.fixture.js';

test('apresenta o resultado real de autenticação e autorização do Boards', async ({ app, page }) => {
  const state = await app.waitForConnection();
  const title = page.locator('#connection-title');

  if (state === 'connected') {
    await expect(title).toHaveText(/^Conectado ao Azure Boards · .+$/);
    return;
  }

  if (state === 'permission_denied') {
    await expect(title).toHaveText('Sem acesso ao projeto ou equipe');
    await expect(app.connection).toContainText(/autenticada|permiss/i);
    return;
  }

  const expectedLabels: Record<string, string> = {
    configure: 'Configuração pendente',
    cli_missing: 'Azure CLI não encontrado',
    login_required: 'Login necessário',
    login_blocked: 'Login bloqueado pela organização',
    auth_failed: 'Não foi possível concluir o login',
    error: 'Não foi possível verificar o acesso',
  };
  expect(expectedLabels[state ?? '']).toBeTruthy();
  await expect(title).toHaveText(expectedLabels[state ?? '']);
});
