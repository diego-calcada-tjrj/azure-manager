import { test, expect } from '../fixtures/application.fixture.js';

test('expande o retorno de um comando quando a exibição sensível está habilitada', async ({ connectedApp, page }) => {
  const sensitiveOutput = page.getByRole('checkbox', { name: /Exibir informações sensíveis no console/ });
  await connectedApp.navigateTo('settings');
  await sensitiveOutput.check();

  await page.getByRole('button', { name: 'Expandir' }).click();
  const responseDetails = page.locator('.command-response').first();
  await expect(responseDetails).toBeVisible({ timeout: 30_000 });
  await expect(responseDetails.locator('pre')).toHaveCount(1, { timeout: 30_000 });
  const responseRow = responseDetails.locator('xpath=ancestor::tr');
  await expect(responseRow).toHaveClass(/command-response-row/);
  await expect(responseRow.locator('td')).toHaveAttribute('colspan', '5');
  await responseDetails.locator('summary').click();
  const responseBody = responseDetails.locator('pre');
  await expect(responseBody).toBeVisible();
  await expect(responseBody).not.toBeEmpty();
  await page.context().grantPermissions(['clipboard-read', 'clipboard-write'], { origin: new URL(page.url()).origin });
  await responseDetails.getByRole('button', { name: 'Copiar retorno' }).click();
  await expect(responseDetails.getByRole('status')).toHaveText('Retorno copiado.');
  await expect.poll(() => page.evaluate(() => navigator.clipboard.readText())).toBe(await responseBody.textContent());

  await sensitiveOutput.uncheck();
});
