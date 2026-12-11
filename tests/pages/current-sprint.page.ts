import { expect, type Locator, type Page } from '@playwright/test';
import { ApplicationPage } from './application.page.js';

export class CurrentSprintPage {
  readonly summary: Locator;
  readonly status: Locator;
  readonly filter: Locator;
  readonly rows: Locator;

  constructor(private readonly page: Page, private readonly app: ApplicationPage) {
    this.summary = page.locator('#current-summary');
    this.status = page.locator('#current-status');
    this.filter = page.getByRole('checkbox', { name: /Exibir apenas itens atribuídos a mim/ });
    this.rows = page.locator('#current-items tbody tr');
  }

  async open(): Promise<void> {
    await this.app.navigateTo('current');
    await expect(this.summary).toBeVisible({ timeout: 120_000 });
    await expect(this.status).toContainText('Consulta concluída.');
  }

  async filterMyItems(): Promise<void> {
    await expect(this.filter).toBeEnabled();
    await this.filter.check();
    await expect(this.page.locator('#current-items tbody tr[data-assigned-to-me="false"]')).toHaveCount(0);
  }
}
