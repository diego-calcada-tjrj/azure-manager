import { test, expect } from '../fixtures/application.fixture.js';
import { PlanningPage } from '../pages/planning.page.js';

test('carrega a prévia de planejamento em modo somente leitura', async ({ connectedApp, page }) => {
  const planning = new PlanningPage(page, connectedApp);
  await planning.open();
  await expect(page.getByText('Prévia somente para leitura. Esta tela não cria nem altera itens no Azure Boards.')).toBeVisible();
  await planning.loadPreview();
  await expect(page.locator('#plan-summary')).toContainText('Histórico considerado');
  await expect(page.locator('#candidates')).toHaveAttribute('aria-busy', 'false');
});
