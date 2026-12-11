import { test, expect } from '../fixtures/application.fixture.js';
import { CurrentSprintPage } from '../pages/current-sprint.page.js';

test('consulta Sprint atual e filtra itens pela identidade autenticada', async ({ connectedApp, page }) => {
  const currentSprint = new CurrentSprintPage(page, connectedApp);
  await currentSprint.open();
  await expect(page.locator('#current-filter-hint')).toContainText('identidade autenticada no Azure Boards');
  const initialRows = await currentSprint.rows.count();
  await currentSprint.expectTasksGroupedUnderTheirParent();

  await currentSprint.filterMyItems();
  await currentSprint.filter.uncheck();
  await expect(currentSprint.rows).toHaveCount(initialRows);
});
