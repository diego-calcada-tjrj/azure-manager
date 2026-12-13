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
