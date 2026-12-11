export type RuntimeConfig = {
  organization: string;
  project: string;
  team: string;
};

/** Reads the test run's temporary config through the app API; no test data is written. */
export function readRuntimeConfig(payload: { config?: Partial<RuntimeConfig> }): RuntimeConfig {
  const config = payload.config;
  if (!config?.organization || !config.project || !config.team) {
    throw new Error('Preencha organização, projeto e equipe na configuração local antes dos testes.');
  }
  return { organization: config.organization, project: config.project, team: config.team };
}
