import type { APIRequestContext } from '@playwright/test';

export type RuntimeConfig = {
  organization: string;
  project: string;
  team: string;
};

/** Checks that the copied local config points at the explicitly allowed test project. */
export async function readRuntimeConfig(request: APIRequestContext): Promise<RuntimeConfig> {
  const response = await request.get('/api/status', { timeout: 15_000 });
  if (!response.ok()) throw new Error(`Falha ao ler configuração da aplicação: HTTP ${response.status()}`);
  const payload = await response.json() as { config?: Partial<RuntimeConfig> };

  const config = payload.config;
  if (!config?.organization || !config.project || !config.team) {
    throw new Error('Configure organização, projeto e equipe de teste antes de executar a suíte.');
  }

  const expectedOrganization = process.env.PLAYWRIGHT_NON_PROD_ORGANIZATION?.trim();
  const expectedProject = process.env.PLAYWRIGHT_NON_PROD_PROJECT?.trim();
  if (!expectedOrganization || !expectedProject) {
    throw new Error('Defina PLAYWRIGHT_NON_PROD_ORGANIZATION e PLAYWRIGHT_NON_PROD_PROJECT para liberar consultas E2E.');
  }
  if (config.organization.replace(/\/$/, '').toLowerCase() !== expectedOrganization.replace(/\/$/, '').toLowerCase()
    || config.project.toLowerCase() !== expectedProject.toLowerCase()) {
    throw new Error('A configuração temporária não corresponde ao projeto Azure DevOps de teste explicitamente autorizado.');
  }

  return { organization: config.organization, project: config.project, team: config.team };
}
