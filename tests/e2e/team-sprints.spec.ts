import { test, expect } from '../fixtures/application.fixture.js';
import { TeamSprintsPage } from '../pages/team-sprints.page.js';
import { SettingsPage } from '../pages/settings.page.js';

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
  const settings = new SettingsPage(page, connectedApp);
  await settings.open();
  const duration = await page.getByLabel('Duração padrão da Sprint').inputValue();
  const sprints = new TeamSprintsPage(page, connectedApp);
  let providerBrowserRequests = 0;
  page.on('request', request => {
    if (new URL(request.url()).hostname === 'feriadosapi.com') providerBrowserRequests++;
  });
  await sprints.open();
  const launcher = page.getByRole('listitem', { name: 'Adicionar nova Sprint' });
  const sprintCard = page.locator('.sprint-card').first();
  const [launcherBox, sprintBox] = await Promise.all([
    launcher.locator('.new-sprint-launch').boundingBox(),
    sprintCard.locator('.sprint-card-content').boundingBox(),
  ]);
  expect(launcherBox).not.toBeNull();
  expect(sprintBox).not.toBeNull();
  expect(Math.abs(launcherBox!.y - sprintBox!.y)).toBeLessThanOrEqual(1);

  await sprints.openNewSprintDraft();

  await expect(page.getByRole('listitem', { name: 'Rascunho de nova Sprint' })).toBeVisible();
  await expect(page.getByLabel('Nome')).not.toHaveValue('');
  await expect(page.getByLabel('Início (1º dia útil)')).not.toHaveValue('');
  await expect(page.getByLabel('Fim (calculado pela duração padrão)')).not.toHaveValue('');
  await expect(page.getByText(/Carnaval em|O fim cai num/)).toHaveCount(0);

  const startInput = page.getByLabel('Início (1º dia útil)');
  const originalStart = await startInput.inputValue();
  const revisedStartDate = new Date(`${originalStart}T00:00:00Z`);
  revisedStartDate.setUTCDate(revisedStartDate.getUTCDate() + 1);
  const holidayRefresh = page.waitForRequest(request => new URL(request.url()).pathname === '/api/sprints/holidays');
  const holidayResponse = page.waitForResponse(response => new URL(response.url()).pathname === '/api/sprints/holidays');
  await startInput.fill(revisedStartDate.toISOString().slice(0, 10));
  await Promise.all([holidayRefresh, holidayResponse]);
  expect(providerBrowserRequests).toBe(0);
  await expect(page.locator('.holiday-state, .holiday-list')).toBeVisible();

  const start = await startInput.inputValue();
  const match = duration.match(/^([1-9]\d*)\s*([dw])$/i);
  expect(match).not.toBeNull();
  const finishDate = new Date(`${start}T00:00:00Z`);
  finishDate.setUTCDate(finishDate.getUTCDate() + Number(match![1]) * (match![2].toLowerCase() === 'w' ? 7 : 1) - 1);
  if (match![2].toLowerCase() === 'd' && finishDate.getUTCDay() === 6) finishDate.setUTCDate(finishDate.getUTCDate() + 2);
  else if (match![2].toLowerCase() === 'd' && finishDate.getUTCDay() === 0) finishDate.setUTCDate(finishDate.getUTCDate() + 1);
  await expect(page.getByLabel('Fim (calculado pela duração padrão)')).toHaveValue(finishDate.toISOString().slice(0, 10));
  await expect(page.getByRole('heading', { name: 'Days off do time' })).toBeVisible();
  const manualDate = page.getByLabel('Data do day off');
  await manualDate.fill(start);
  await page.getByRole('button', { name: 'Adicionar', exact: true }).click();
  const displayedManualDate = new Intl.DateTimeFormat('pt-BR', {
    day: '2-digit', month: '2-digit', year: 'numeric', timeZone: 'UTC',
  }).format(new Date(`${start}T00:00:00Z`));
  const manualDayRow = page.locator('.manual-day').filter({ hasText: displayedManualDate });
  await expect(manualDayRow).toBeVisible();
  await page.getByRole('button', { name: `Remover day off de ${displayedManualDate}` }).click();
  await expect(manualDayRow).toHaveCount(0);

  await page.getByRole('button', { name: 'Cancelar', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Nova Sprint' })).toBeVisible();
});
