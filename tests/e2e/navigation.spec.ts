import { test, expect } from '../fixtures/app.fixture.js';

test('acessa as telas pelo menu usando a aplicação e a API reais', async ({ page, connectedApp }) => {
  test.setTimeout(120_000);
  await connectedApp.navigateTo('current');
  const versions = await page.evaluate(async () => {
    const response = await fetch('/api/version', { cache: 'no-store' });
    return response.json();
  });
  expect(versions.server).toMatch(/^[a-f0-9]{64}$/);
  expect(versions.frontend).toMatch(/^[a-f0-9]{64}$/);

  const current = page.locator('nav').getByRole('button', { name: 'Sprint atual', exact: true });
  await expect(page.locator('#page-current')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Sprint atual' })).toBeVisible();
  await expect(page.locator('#current-summary')).toBeVisible({ timeout: 60_000 });
  await expect(page.locator('#current-status')).toContainText('Consulta concluída.');
  await expect(page.locator('#current-filter-hint')).toContainText('identidade autenticada no Azure Boards');
  const myItemsFilter = page.getByRole('checkbox', { name: /Exibir apenas itens atribuídos a mim/ });
  await expect(myItemsFilter).toBeEnabled();
  const allCurrentItemRows = await page.locator('#current-items tbody tr').count();
  await myItemsFilter.check();
  await expect(page.locator('#current-items tbody tr[data-assigned-to-me="false"]')).toHaveCount(0);
  await myItemsFilter.uncheck();
  await expect(page.locator('#current-items tbody tr')).toHaveCount(allCurrentItemRows);

  const planning = page.locator('nav').getByRole('button', { name: 'Criar novo planejamento', exact: true });
  await planning.click();
  await expect(page.locator('#page-planning')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Criar novo planejamento' })).toBeVisible();
  await expect(planning).toHaveAttribute('aria-current', 'page');
  await page.getByRole('button', { name: 'Carregar sugestões' }).click();
  await expect(page.locator('#plan-status')).toContainText('Prévia carregada.', { timeout: 90_000 });
  await expect(page.getByRole('heading', { name: 'Sugestão de Planejamento' })).toBeVisible();
  await expect(page.locator('#plan-summary')).toContainText('Sprint Selecionada');
  await expect(page.locator('#plan-summary')).not.toContainText('Sprint sugerida');
  const selectedSprintCard = page.locator('#plan-summary > div:nth-child(2)');
  const selectedSprintControl = selectedSprintCard.getByRole('combobox', { name: 'Sprint Selecionada' });
  expect(await selectedSprintControl.locator('option').count()).toBeGreaterThan(1);
  await expect(selectedSprintCard.locator('small')).toHaveCount(1);
  await expect(selectedSprintCard.locator('small')).toHaveText(/^\d{2}\/[a-zç]{3}\/\d{4}( até \d{2}\/[a-zç]{3}\/\d{4})?$/);
  await expect(selectedSprintCard.locator('small')).toHaveCSS('display', 'block');
  const selectedSprintId = await selectedSprintControl.inputValue();
  const availableSprintOptions = await selectedSprintControl.locator('option').evaluateAll(options =>
    options.map(element => {
      const option = element as HTMLOptionElement;
      return { value: option.value, disabled: option.disabled };
    }),
  );
  const alternateSprintId = availableSprintOptions.find(option => !option.disabled && option.value !== selectedSprintId)?.value;
  if (!alternateSprintId) throw new Error('Não há outra Sprint com histórico suficiente para selecionar.');
  const updatedPlanResponsePromise = page.waitForResponse(response =>
    new URL(response.url()).pathname === '/api/plan' && response.request().method() === 'POST',
  );
  await selectedSprintControl.selectOption(alternateSprintId);
  const updatedPlanResponse = await updatedPlanResponsePromise;
  expect(updatedPlanResponse.ok()).toBe(true);
  const updatedPlan = await updatedPlanResponse.json() as {
    plan: { target: { id: string } };
    candidates: Array<{ last_assigned_to: string; last_pbi_sprint: string }>;
  };
  expect(updatedPlan.plan.target.id).toBe(alternateSprintId);
  await expect(page.locator('#plan-info')).toContainText('atribuídos a você');
  expect(updatedPlan.candidates.every(candidate =>
    typeof candidate.last_assigned_to === 'string' && typeof candidate.last_pbi_sprint === 'string',
  )).toBe(true);
  await expect(selectedSprintControl).toHaveValue(alternateSprintId);
  await expect(page.locator('#candidates')).toHaveAttribute('data-target-iteration-id', alternateSprintId);
  await expect(page.locator('#plan-status')).toContainText('Prévia carregada.');
  const displayedPbis = page.locator('#candidates .pbi');
  for (let index = 0; index < await displayedPbis.count(); index += 1) {
    await expect(displayedPbis.nth(index).locator('.assigned-to')).toContainText('Assigned To:');
  }

  const settings = page.locator('nav').getByRole('button', { name: 'Configurações', exact: true });
  await settings.click();
  await expect(page.locator('#page-settings')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Configurações' })).toBeVisible();
  await expect(settings).toHaveAttribute('aria-current', 'page');
  const darkTheme = page.getByRole('checkbox', { name: /Usar tema escuro/ });
  await expect(darkTheme).not.toBeChecked();
  await darkTheme.check();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(14, 26, 39)');
  expect(await page.evaluate(() => localStorage.getItem('app-theme'))).toBe('dark');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await settings.click();
  const persistedDarkTheme = page.getByRole('checkbox', { name: /Usar tema escuro/ });
  await expect(persistedDarkTheme).toBeChecked();
  await persistedDarkTheme.uncheck();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  expect(await page.evaluate(() => localStorage.getItem('app-theme'))).toBe('light');

  await current.click();
  await expect(page.locator('#page-current')).toBeVisible();
  await expect(current).toHaveAttribute('aria-current', 'page');

  const sprints = page.locator('nav').getByRole('button', { name: 'Sprints do time', exact: true });
  await sprints.click();
  await expect(page.locator('#page-sprints')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Sprints do time' })).toBeVisible();
  await expect(page.locator('#sprints-timeline .sprint-card')).not.toHaveCount(0, { timeout: 60_000 });
  await expect(page.locator('#sprints-timeline .sprint-card.current')).toHaveCount(1);
  await expect(page.locator('#sprints-timeline .sprint-card.current .current-hint')).toHaveText('Você está nesta Sprint');
  await expect(page.locator('#sprints-timeline .sprint-card time').first()).toHaveAttribute('datetime', /^\d{4}-\d{2}-\d{2}$/);
  const currentCapacity = page.locator('#sprints-timeline .sprint-card.current');
  await expect(currentCapacity.locator('.capacity-grid .capacity-stat')).toHaveCount(3, { timeout: 60_000 });
  await expect(currentCapacity.locator('.team-days-off strong')).toHaveText('Dias de folga do time');
  const loggedCapacityCommands = await page.evaluate(async () => {
    const response = await fetch('/api/commands');
    const data = await response.json() as { commands: Array<{ command: string }> };
    return data.commands;
  });
  expect(loggedCapacityCommands.some(command => command.command.includes('--resource capacities') && command.command.includes('project=<redigido>'))).toBe(true);
  await expect(page.locator('#sprints-loading')).toBeHidden();
  await expect(page.locator('#sprints-table')).toHaveAttribute('aria-busy', 'false');
  const initialWindowCount = await page.locator('#sprints-timeline .sprint-card').count();
  expect(initialWindowCount).toBeGreaterThan(0);
  expect(initialWindowCount).toBeLessThanOrEqual(7);
  await expect(sprints).toHaveAttribute('aria-current', 'page');

  await expect(page.getByRole('button', { name: 'Carregar todas as anteriores' })).toHaveCount(0);
  const timeline = page.locator('#sprints-table');
  const initialCount = await page.locator('#sprints-timeline .sprint-card').count();
  await timeline.hover();
  await page.mouse.wheel(-1200, 0);
  await expect.poll(() => page.locator('#sprints-timeline .sprint-card').count()).toBeGreaterThan(initialCount);

  const newer = page.getByRole('button', { name: 'Carregar todas as próximas' });
  const beforeNewerCount = await page.locator('#sprints-timeline .sprint-card').count();
  if (await newer.isEnabled()) {
    await newer.click();
    await expect(newer).toBeDisabled();
    await expect.poll(() => page.locator('#sprints-timeline .sprint-card').count()).toBeGreaterThan(beforeNewerCount);
  }
  const sprintCountText = await page.locator('#sprints-count').textContent() || '';
  const sprintCountMatch = sprintCountText.match(/^(\d+) de (\d+) sprints$/);
  if (!sprintCountMatch) throw new Error(`Formato inesperado na contagem de Sprints: ${sprintCountText}`);
  const loadedSprintCount = Number(sprintCountMatch[1]);
  const totalSprints = Number(sprintCountMatch[2]);
  expect(loadedSprintCount).toBeGreaterThan(initialCount);
  expect(loadedSprintCount).toBeLessThanOrEqual(totalSprints);
  await expect(page.locator('#sprints-timeline .sprint-card')).toHaveCount(loadedSprintCount);

  const sidebar = page.locator('.sidebar');
  await expect(sidebar).toHaveCSS('position', 'sticky');
  for (const viewport of [{ width: 1280, height: 480 }, { width: 390, height: 480 }]) {
    await page.setViewportSize(viewport);
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(0);
    await expect.poll(() => sidebar.evaluate(element => Math.round(element.getBoundingClientRect().top))).toBe(0);
  }
});
