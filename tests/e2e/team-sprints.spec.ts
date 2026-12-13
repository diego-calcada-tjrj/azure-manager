import { test, expect } from '../fixtures/application.fixture.js';
import { TeamSprintsPage } from '../pages/team-sprints.page.js';

test('exibe Sprint corrente, datas e capacidade consultada', async ({ connectedApp, page }) => {
  const sprints = new TeamSprintsPage(page, connectedApp);
  await sprints.open();
  const currentSprint = await sprints.expectCurrentSprint();
  await expect(currentSprint.locator('.capacity-grid .capacity-stat')).toHaveCount(3, { timeout: 120_000 });
  await expect(currentSprint.locator('.team-days-off strong')).toHaveText('Dias de folga do time');
});

test('permite pré-visualizar um ajuste de datas e cancelar sem salvar', async ({ connectedApp, page }) => {
  const sprints = new TeamSprintsPage(page, connectedApp);
  await sprints.open();
  const currentSprint = await sprints.expectCurrentSprint();
  const originalDates = await currentSprint.locator('.sprint-dates').innerText();

  await sprints.enterDateEditMode();
  await currentSprint.locator('[data-date-adjust="1"]').click();
  await expect(currentSprint.locator('.sprint-dates')).not.toHaveText(originalDates);
  await expect(page.getByRole('button', { name: 'Confirmar alterações' })).toBeEnabled();

  await sprints.cancelDateEditMode();
  await expect(currentSprint.locator('.sprint-dates')).toHaveText(originalDates);
});

test('abre e cancela o rascunho de uma nova Sprint sem criar no Azure', async ({ connectedApp, page }) => {
  const sprints = new TeamSprintsPage(page, connectedApp);
  await sprints.open();
  await sprints.openNewSprintDraft();

  await expect(page.getByRole('listitem', { name: 'Rascunho de nova Sprint' })).toBeVisible();
  await expect(page.getByLabel('Nome')).not.toHaveValue('');
  await expect(page.getByLabel('Início (1º dia útil)')).not.toHaveValue('');
  await expect(page.getByLabel('Fim (1 mês)')).not.toHaveValue('');

  await page.getByRole('button', { name: 'Cancelar', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Nova Sprint' })).toBeVisible();
});
