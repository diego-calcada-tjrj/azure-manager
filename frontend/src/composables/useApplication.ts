import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { getJson, postJson } from '../services/api';
import { readBooleanPreference } from '../services/preferences';
import { defaultConfig } from '../types';
import type { AppConfig, AuthState, ConnectionState, ConnectionStatus } from '../types';

interface StatusResponse {
  az_available: boolean;
  config: AppConfig;
  auth: AuthState;
}

type Page = 'sprints' | 'duplicate' | 'settings';
const connectionTitles: Record<ConnectionState, string> = {
  connected: 'Conectado ao Azure Boards', checking: 'Verificando acesso…',
  auth_pending: 'Login em andamento…', configure: 'Configuração pendente',
  cli_missing: 'Azure CLI não encontrado', login_required: 'Login necessário',
  login_blocked: 'Login bloqueado pela organização', permission_denied: 'Sem acesso ao projeto ou equipe',
  auth_failed: 'Não foi possível concluir o login', error: 'Não foi possível verificar o acesso',
};
const connectionActions: Record<ConnectionState, string> = {
  connected: 'Verificar agora', checking: 'Verificando…', auth_pending: 'Aguardando login…',
  configure: 'Configurar', cli_missing: 'Ver instruções', login_required: 'Entrar com Microsoft',
  login_blocked: 'Ver detalhes', permission_denied: 'Ver configurações',
  auth_failed: 'Ver detalhes', error: 'Tentar novamente',
};

export function useApplication() {
  const page = ref<Page>('sprints');
  const config = ref<AppConfig>({ ...defaultConfig });
  const ready = ref(false);
  const connection = ref<ConnectionStatus>({ state: 'checking', detail: 'Validando sua sessão do Azure CLI e o acesso à equipe.' });
  const authOutput = ref('');
  const showSensitive = ref(readBooleanPreference('show-sensitive-commands'));
  const connectionTitle = computed(() => connection.value.state === 'connected' && connection.value.user_name
    ? `${connectionTitles.connected} · ${connection.value.user_name}`
    : connectionTitles[connection.value.state] || 'Estado da conexão');
  const connectionAction = computed(() => connectionActions[connection.value.state] || 'Verificar agora');
  const actionDisabled = computed(() => ['checking', 'auth_pending'].includes(connection.value.state));
  let loginPending = false;
  let loginStarted = false;
  let authHandled = false;
  let connectionTimer: ReturnType<typeof setTimeout> | undefined;
  let authTimer: ReturnType<typeof setTimeout> | undefined;
  let versionTimer: ReturnType<typeof setTimeout> | undefined;
  let currentVersion = '';

  function setConnection(state: ConnectionState, detail = '', userName = '') {
    connection.value = { state, detail, user_name: userName };
  }

  async function checkConnection(values = config.value) {
    if (loginPending) {
      setConnection('auth_pending', 'Conclua o login iniciado pelo Azure CLI.');
      return;
    }
    setConnection('checking', 'Validando a sessão e o acesso às iterações da equipe.');
    try {
      const result = await postJson<ConnectionStatus>('/api/connection', values);
      setConnection(result.state, result.detail, result.user_name);
    } catch (cause) {
      setConnection('error', cause instanceof Error ? cause.message : 'Falha ao verificar acesso.');
    }
    clearTimeout(connectionTimer);
    connectionTimer = setTimeout(() => {
      if (document.visibilityState === 'visible') void checkConnection();
    }, 60_000);
  }

  async function refreshStatus() {
    try {
      const result = await getJson<StatusResponse>('/api/status');
      config.value = { ...defaultConfig, ...result.config };
      if (!result.az_available) setConnection('cli_missing', 'Instale o Azure CLI neste ambiente para acessar o Azure Boards.');
      else if (!config.value.organization || !config.value.project || !config.value.team) {
        setConnection('configure', 'Informe organização, projeto e equipe em Configurações.');
      } else void checkConnection(config.value);
      ready.value = true;
      void pollAuth();
    } catch (cause) {
      setConnection('error', cause instanceof Error ? cause.message : 'Falha ao carregar aplicação.');
      ready.value = true;
    }
  }

  async function pollAuth() {
    try {
      const { auth } = await getJson<StatusResponse>('/api/status');
      if (loginStarted && (auth.running || auth.output)) authOutput.value = auth.output;
      if (loginPending && !auth.running && auth.success !== null && !authHandled) {
        authHandled = true;
        loginPending = false;
        if (auth.success) await checkConnection();
        else if (auth.output.includes('53003')) {
          setConnection('login_blocked', 'A política de acesso da organização bloqueou o login. Veja os detalhes em Configurações.');
        } else setConnection('auth_failed', 'Consulte os detalhes do Azure CLI em Configurações e tente novamente.');
      }
    } catch { /* a próxima consulta tenta novamente */ }
    authTimer = setTimeout(() => { void pollAuth(); }, 1600);
  }

  async function startLogin() {
    page.value = 'settings';
    loginPending = true;
    loginStarted = true;
    authHandled = false;
    authOutput.value = 'Aguardando o Azure CLI iniciar a autenticação...';
    setConnection('auth_pending', 'Conclua o login iniciado pelo Azure CLI.');
    try {
      await postJson('/api/login', config.value);
    } catch (cause) {
      loginPending = false;
      setConnection('error', cause instanceof Error ? cause.message : 'Falha ao iniciar login.');
    }
  }

  function handleConnectionAction() {
    if (connection.value.state === 'login_required') void startLogin();
    else if (['configure', 'cli_missing', 'permission_denied', 'login_blocked', 'auth_failed'].includes(connection.value.state)) {
      page.value = 'settings';
    } else void checkConnection();
  }

  function settingsSaved(value: AppConfig) {
    config.value = { ...value };
    void checkConnection(config.value);
  }

  function updateSensitive(event: StorageEvent) {
    if (event.key === 'show-sensitive-commands') showSensitive.value = event.newValue === 'true';
  }

  async function pollVersion() {
    try {
      const version = JSON.stringify(await getJson('/api/version'));
      if (currentVersion && version !== currentVersion) {
        window.location.reload();
        return;
      }
      currentVersion = version;
    } catch { /* mantém a aplicação disponível durante reinícios do servidor */ }
    versionTimer = setTimeout(() => { void pollVersion(); }, 1500);
  }

  function onVisible() {
    if (document.visibilityState === 'visible') void checkConnection();
  }

  onMounted(() => {
    void refreshStatus();
    void pollVersion();
    window.addEventListener('storage', updateSensitive);
    document.addEventListener('visibilitychange', onVisible);
  });
  onBeforeUnmount(() => {
    clearTimeout(connectionTimer);
    clearTimeout(authTimer);
    clearTimeout(versionTimer);
    window.removeEventListener('storage', updateSensitive);
    document.removeEventListener('visibilitychange', onVisible);
  });

  return {
    page, config, ready, connection, connectionTitle, connectionAction,
    actionDisabled, authOutput, showSensitive, checkConnection,
    handleConnectionAction, startLogin, settingsSaved,
  };
}
