import { test, expect } from '../fixtures/application.fixture.js';

test('pré-visualiza somente a seleção e cancelar preserva a seleção sem criar itens', async ({ connectedApp, page }) => {
  await connectedApp.navigateTo('duplicate');

  const origin = page.getByLabel('Origem');
  const destination = page.getByLabel('Destino');
  await expect(origin).toBeEnabled({ timeout: 60_000 });
  await expect(destination).toBeEnabled();
  await expect(origin.locator('option')).not.toHaveCount(0);
  await expect(destination.locator('option')).not.toHaveCount(0);
  await expect(page.locator('#duplicate-list')).not.toContainText('Carregando work items', { timeout: 60_000 });

  const checkboxes = page.locator('#duplicate-list input[data-work-item-id]');
  const itemCount = await checkboxes.count();
  test.skip(itemCount === 0, 'A Sprint de origem não possui work items selecionáveis nesta área.');

  const firstItemId = await checkboxes.first().getAttribute('data-work-item-id');
  await checkboxes.first().check();
  await expect(page.locator('#duplicate-list input:checked')).not.toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Pré-visualizar' })).toBeEnabled();
  await page.getByRole('button', { name: 'Pré-visualizar' }).click();

  const dialog = page.getByRole('dialog', { name: 'Pré-visualização' });
  await expect(dialog).toBeVisible();
  await expect(dialog.locator('[data-item-id]')).toHaveCount(await page.locator('#duplicate-list input:checked').count());
  await expect(dialog.locator('input[type="checkbox"]')).toHaveCount(0);
  await expect(dialog.getByRole('button', { name: 'Criar WI’s' })).toBeVisible();

  await dialog.getByRole('button', { name: 'Cancelar' }).click();
  await expect(dialog).not.toBeVisible();
  await expect(page.locator(`#duplicate-list input[data-work-item-id="${firstItemId}"]`)).toBeChecked();
});
