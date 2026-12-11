import { expect, type Locator, type Page } from '@playwright/test';
import { ApplicationPage } from './application.page.js';

export class PlanningPage {
  readonly status: Locator;

  constructor(private readonly page: Page, private readonly app: ApplicationPage) {
    this.status = page.locator('#plan-status');
  }

  async open(): Promise<void> {
    await this.app.navigateTo('planning');
    await expect(this.page.getByRole('heading', { name: 'Criar novo planejamento' })).toBeVisible();
  }

  async loadPreview(): Promise<void> {
    await this.page.getByRole('button', { name: 'Carregar sugestões' }).click();
    await expect(this.status).toContainText('Prévia carregada. Nenhum item foi alterado.', { timeout: 120_000 });
    await expect(this.page.getByRole('heading', { name: 'Sugestão de Planejamento' })).toBeVisible();
    await expect(this.page.getByRole('combobox', { name: 'Sprint Selecionada' })).toBeVisible();
  }
}
