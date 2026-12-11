import { expect, type Locator, type Page } from '@playwright/test';

const navigationLabels = {
  current: 'Sprint atual',
  sprints: 'Sprints do time',
  planning: 'Criar novo planejamento',
  settings: 'Configurações',
} as const;

export type AppSection = keyof typeof navigationLabels;

export class AppPage {
  readonly page: Page;
  readonly connection: Locator;

  constructor(page: Page) {
    this.page = page;
    this.connection = page.locator('#connection-bar');
  }

  async open(): Promise<void> {
    await this.page.goto('/');
  }

  async navigateTo(section: AppSection): Promise<void> {
    await this.page.getByRole('navigation').getByRole('button', {
      name: navigationLabels[section],
      exact: true,
    }).click();
    await expect(this.page.locator(`#page-${section}`)).toBeVisible();
  }

  async waitForConnection(): Promise<string | null> {
    await expect(this.connection).not.toHaveAttribute('data-state', 'checking', { timeout: 90_000 });
    return this.connection.getAttribute('data-state');
  }

  async expectConnected(): Promise<void> {
    await expect(this.connection).toHaveAttribute('data-state', 'connected', { timeout: 90_000 });
  }
}
