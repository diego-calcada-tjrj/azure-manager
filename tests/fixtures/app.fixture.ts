import { test as base, expect } from '@playwright/test';
import { AppPage } from '../pages/app.page.js';

type Fixtures = {
  app: AppPage;
  connectedApp: AppPage;
};

export const test = base.extend<Fixtures>({
  app: async ({ page }, use) => {
    const app = new AppPage(page);
    await app.open();
    await use(app);
  },
  connectedApp: async ({ app }, use) => {
    await app.expectConnected();
    await use(app);
  },
});

export { expect };
