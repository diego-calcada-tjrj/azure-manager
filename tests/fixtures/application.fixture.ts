import { test as base, expect } from '@playwright/test';
import { ApplicationPage } from '../pages/application.page.js';
import { ensureBoardsAccess } from '../support/authentication.js';
import { readRuntimeConfig, type RuntimeConfig } from '../support/runtime-config.js';

type Fixtures = {
  app: ApplicationPage;
  connectedApp: ApplicationPage;
  runtimeConfig: RuntimeConfig;
};

export const test = base.extend<Fixtures>({
  app: async ({ page, runtimeConfig }, use) => {
    if (!runtimeConfig.organization || !runtimeConfig.project || !runtimeConfig.team) {
      throw new Error('Configuração do alvo E2E incompleta.');
    }
    const app = new ApplicationPage(page);
    await app.open();
    await use(app);
  },
  runtimeConfig: async ({ request }, use) => use(await readRuntimeConfig(request)),
  connectedApp: async ({ app, page }, use, testInfo) => {
    testInfo.setTimeout(180_000);
    await ensureBoardsAccess(page, app, testInfo);
    await use(app);
  },
});

export { expect };
