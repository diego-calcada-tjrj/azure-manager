import { expect, type Locator, type Page } from '@playwright/test';
import { ApplicationPage } from './application.page.js';

export class TeamSprintsPage {
  readonly timeline: Locator;
  readonly cards: Locator;

  constructor(private readonly page: Page, private readonly app: ApplicationPage) {
    this.timeline = page.getByRole('list', { name: 'Sprints em ordem cronológica' });
    this.cards = this.timeline.locator('.sprint-card');
  }

  async open(): Promise<void> {
    await this.app.navigateTo('sprints');
    await expect(this.cards.first()).toBeVisible({ timeout: 120_000 });
  }

  async expectCurrentSprint(): Promise<Locator> {
    const currentSprint = this.timeline.locator('.sprint-card.current');
    await expect(currentSprint).toHaveCount(1);
    await expect(currentSprint.locator('time').first()).toHaveAttribute('datetime', /^\d{4}-\d{2}-\d{2}$/);
    return currentSprint;
  }

  async enterDateEditMode(): Promise<void> {
    await this.page.getByRole('button', { name: 'Editar datas' }).click();
    await expect(this.page.getByRole('status').filter({ hasText: 'Modo de edição de datas de Sprints' })).toBeVisible();
  }

  async cancelDateEditMode(): Promise<void> {
    await this.page.getByRole('button', { name: 'Cancelar', exact: true }).click();
    await expect(this.page.getByRole('button', { name: 'Editar datas' })).toBeVisible();
  }

  async openNewSprintDraft(): Promise<void> {
    const loadAll = this.page.getByRole('button', { name: 'Carregar todas as próximas' });
    if (await loadAll.isEnabled()) {
      await loadAll.click();
      await expect(loadAll).toBeDisabled({ timeout: 120_000 });
    }
    await this.page.getByRole('button', { name: 'Nova Sprint' }).click();
  }
}
