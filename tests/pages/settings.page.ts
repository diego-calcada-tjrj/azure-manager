import { expect, type Page } from '@playwright/test';
import { ApplicationPage } from './application.page.js';

export class SettingsPage {
  constructor(private readonly page: Page, private readonly app: ApplicationPage) {}

  async open(): Promise<void> {
    await this.app.navigateTo('settings');
    await expect(this.page.getByRole('heading', { name: 'Configurações' })).toBeVisible();
  }

  async startMicrosoftLogin(): Promise<void> {
    await this.page.getByRole('button', { name: 'Entrar com Microsoft' }).click();
    await expect(this.page.locator('#auth-box')).toBeVisible();
  }
}
