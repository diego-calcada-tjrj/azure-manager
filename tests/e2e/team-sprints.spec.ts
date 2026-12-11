import { test, expect } from '../fixtures/application.fixture.js';
import { TeamSprintsPage } from '../pages/team-sprints.page.js';

test('exibe Sprint corrente, datas e capacidade consultada', async ({ connectedApp, page }) => {
  const sprints = new TeamSprintsPage(page, connectedApp);
  await sprints.open();
  const currentSprint = await sprints.expectCurrentSprint();
  await expect(currentSprint.locator('.capacity-grid .capacity-stat')).toHaveCount(3, { timeout: 120_000 });
  await expect(currentSprint.locator('.team-days-off strong')).toHaveText('Dias de folga do time');
});
