import { expect, type Locator, type Page } from '@playwright/test';

export const sections = {
  current: 'Sprint atual',
  sprints: 'Sprints do time',
  planning: 'Criar novo planejamento',
  duplicate: 'Duplicar Sprint',
  settings: 'Configurações',
} as const;

export type Section = keyof typeof sections;

export class ApplicationPage {
  readonly page: Page;
  readonly connection: Locator;

  constructor(page: Page) {
    this.page = page;
    this.connection = page.getByRole('status').filter({ has: page.locator('#connection-title') });
  }

  async open(): Promise<void> {
    await this.page.goto('/');
  }

  async navigateTo(section: Section): Promise<void> {
    await this.page.getByRole('navigation', { name: 'Menu principal' })
      .getByRole('button', { name: sections[section], exact: true }).click();
    await expect(this.page.locator(`#page-${section}`)).toBeVisible();
  }

  async connectionState(): Promise<string | null> {
    await expect(this.connection).not.toHaveAttribute('data-state', 'checking', { timeout: 120_000 });
    return this.connection.getAttribute('data-state');
  }
}
