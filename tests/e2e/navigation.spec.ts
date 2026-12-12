import { test, expect } from '../fixtures/application.fixture.js';
import { sections } from '../pages/application.page.js';

test('navega pelas seções principais com estado acessível', async ({ connectedApp, page }) => {
  const versions = await page.evaluate(async () => {
    const response = await fetch('/api/version', { cache: 'no-store' });
    if (!response.ok) throw new Error(`Falha ao ler versão: HTTP ${response.status}`);
    return response.json();
  }) as { server: string; frontend: string };
  expect(versions.server).toMatch(/^[a-f0-9]{64}$/);
  expect(versions.frontend).toMatch(/^[a-f0-9]{64}$/);

  for (const section of ['sprints', 'planning', 'duplicate', 'settings', 'current'] as const) {
    await connectedApp.navigateTo(section);
    await expect(page.getByRole('heading', { name: sections[section] })).toBeVisible();
    await expect(page.getByRole('navigation', { name: 'Menu principal' })
      .getByRole('button', { name: sections[section], exact: true })).toHaveAttribute('aria-current', 'page');
  }
});
