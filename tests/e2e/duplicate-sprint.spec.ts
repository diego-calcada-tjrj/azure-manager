import { test, expect } from '../fixtures/application.fixture.js';

test('pré-visualiza somente a seleção e cancelar preserva a seleção sem criar itens', async ({ connectedApp, page }) => {
  await connectedApp.navigateTo('duplicate');

  await expect(page.getByRole('checkbox', { name: 'Somente atribuídos a mim' })).toBeChecked();
  const origin = page.getByLabel('Origem');
  const destination = page.getByLabel('Destino');
  await expect(origin).toBeEnabled({ timeout: 60_000 });
  await expect(destination).toBeEnabled();
  await expect(origin.locator('option')).not.toHaveCount(0);
  await expect(destination.locator('option')).not.toHaveCount(0);
  await expect(page.locator('#duplicate-list')).not.toContainText('Carregando work items', { timeout: 60_000 });
  const hasParentContext = await page.locator('#duplicate-list .duplicate-context-parent').count() > 0;
  if (hasParentContext) await expect(page.locator('#duplicate-parent-context-banner')).toBeVisible();
  else await expect(page.locator('#duplicate-parent-context-banner')).toBeHidden();

  const checkboxes = page.locator('#duplicate-list input[data-work-item-id]');
  const itemCount = await checkboxes.count();
  test.skip(itemCount === 0, 'A Sprint de origem não possui work items selecionáveis nesta área.');

  const firstItemId = await checkboxes.first().getAttribute('data-work-item-id');
  await checkboxes.first().check();
  await expect(page.locator('#duplicate-list input:checked')).not.toHaveCount(0);
  const selectAll = page.getByRole('checkbox', { name: 'Selecionar Todos' });
  await selectAll.check();
  await expect(selectAll).toBeChecked();
  await expect(page.locator('#duplicate-list input:not(:checked)')).toHaveCount(0);
  await selectAll.uncheck();
  await expect(selectAll).not.toBeChecked();
  await expect(page.locator('#duplicate-list input:checked')).toHaveCount(0);
  await selectAll.check();
  await expect(page.getByRole('button', { name: 'Pré-visualizar' })).toBeEnabled();
  await page.getByRole('button', { name: 'Pré-visualizar' }).click();

  const dialog = page.getByRole('dialog', { name: 'Pré-visualização' });
  await expect(dialog).toBeVisible();
  const selectedCount = Number((await page.locator('#duplicate-count').innerText()).match(/\d+/)?.[0]);
  await expect(dialog.locator('[data-item-id]')).toHaveCount(selectedCount);
  await expect(dialog.locator('input[type="checkbox"]')).toHaveCount(0);
  await expect(dialog.getByRole('button', { name: 'Criar WI’s' })).toBeVisible();

  await dialog.getByRole('button', { name: 'Cancelar' }).click();
  await expect(dialog).not.toBeVisible();
  await expect(page.locator(`#duplicate-list input[data-work-item-id="${firstItemId}"]`)).toBeChecked();
});

test('seleção do PBI e das Tasks irmãs mantém as regras independentes', async ({ connectedApp, page }) => {
  await connectedApp.navigateTo('duplicate');
  await expect(page.getByLabel('Origem')).toBeEnabled({ timeout: 60_000 });
  await expect(page.locator('#duplicate-list')).not.toContainText('Carregando work items', { timeout: 60_000 });

  const groups = page.locator('#duplicate-list .duplicate-group');
  let selectedGroup = groups.first();
  let foundGroup = false;
  for (let index = 0; index < await groups.count(); index += 1) {
    const group = groups.nth(index);
    if (await group.locator('.duplicate-children input[data-work-item-id]').count() >= 2) {
      selectedGroup = group;
      foundGroup = true;
      break;
    }
  }
  test.skip(!foundGroup, 'A Sprint de origem não tem um PBI com pelo menos duas Tasks visíveis atribuídas a você.');

  const parent = selectedGroup.locator(':scope > .duplicate-row input[data-work-item-id]');
  const tasks = selectedGroup.locator('.duplicate-children input[data-work-item-id]');
  await parent.check();
  for (let index = 0; index < await tasks.count(); index += 1) await expect(tasks.nth(index)).toBeChecked();

  await tasks.first().uncheck();
  await expect(tasks.first()).not.toBeChecked();
  await expect(tasks.nth(1)).toBeChecked();
  await expect(parent).toBeChecked();
  await expect(page.getByRole('checkbox', { name: 'Selecionar Todos' })).toHaveJSProperty('indeterminate', true);

  await parent.uncheck();
  for (let index = 0; index < await tasks.count(); index += 1) await expect(tasks.nth(index)).not.toBeChecked();

  await tasks.first().check();
  await expect(parent).toBeChecked();
  await expect(tasks.nth(1)).not.toBeChecked();
});
