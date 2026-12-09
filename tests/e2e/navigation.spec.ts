import { test, expect } from '@playwright/test';

test('acessa as telas pelo menu usando a aplicação e a API reais', async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto('/');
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
  await expect(page.locator('#plan-summary')).toContainText('Sprint Selecionada');
  await expect(page.locator('#plan-summary')).not.toContainText('Sprint sugerida');
  const selectedSprintCard = page.locator('#plan-summary > div:nth-child(2)');
  await expect(selectedSprintCard.locator('small')).toHaveCount(2);
  await expect(selectedSprintCard.locator('small').nth(1)).toHaveText(/^\d{2}\/[a-zç]{3}\/\d{4}( até \d{2}\/[a-zç]{3}\/\d{4})?$/);
  await expect(selectedSprintCard.locator('small').nth(1)).toHaveCSS('display', 'block');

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
