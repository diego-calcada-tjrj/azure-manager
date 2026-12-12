<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import CommandConsole from './components/CommandConsole.vue';
import ConnectionBar from './components/ConnectionBar.vue';
import DuplicateSprintPage from './pages/DuplicateSprintPage.vue';
import SettingsPage from './pages/SettingsPage.vue';
import TeamSprintsPage from './pages/TeamSprintsPage.vue';
import { getJson, postJson } from './services/api';
import { defaultConfig, type AppConfig } from './types';

type AuthInfo = { running: boolean; output: string; success: boolean | null };
type StatusResponse = { az_available: boolean; config: AppConfig; auth: AuthInfo };
const page = ref('sprints'); const config = ref<AppConfig>({ ...defaultConfig }); const ready = ref(false);
const connectionState = ref('checking'); const connectionDetail = ref('Validando sua sessão do Azure CLI e o acesso à equipe.');
const userName = ref(''); const authOutput = ref(''); const showSensitive = ref(localStorage.getItem('show-sensitive-commands') === 'true');
const connectionTitle = computed(() => ({ connected: 'Conectado ao Azure Boards', checking: 'Verificando acesso…', auth_pending: 'Login em andamento…', configure: 'Configuração pendente', cli_missing: 'Azure CLI não encontrado', login_required: 'Login necessário', login_blocked: 'Login bloqueado pela organização', permission_denied: 'Sem acesso ao projeto ou equipe', auth_failed: 'Não foi possível concluir o login', error: 'Não foi possível verificar o acesso' }[connectionState.value] || 'Estado da conexão'));
const connectionActionLabel = computed(() => ({ connected: 'Verificar agora', checking: 'Verificando…', auth_pending: 'Aguardando login…', configure: 'Configurar', cli_missing: 'Ver instruções', login_required: 'Entrar com Microsoft', login_blocked: 'Ver detalhes', permission_denied: 'Ver configurações', auth_failed: 'Ver detalhes', error: 'Tentar novamente' }[connectionState.value] || 'Verificar agora'));
const actionDisabled = computed(() => ['checking', 'auth_pending'].includes(connectionState.value));
const loginPending = ref(false); const loginStarted = ref(false); const authHandled = ref(false);
let connectionTimer: ReturnType<typeof setTimeout> | undefined; let authTimer: ReturnType<typeof setTimeout> | undefined; let versionTimer: ReturnType<typeof setTimeout> | undefined; let currentVersion = '';

function paint(state: string, detail = '', user = '') { connectionState.value = state; connectionDetail.value = detail; userName.value = user; }
async function checkConnection(values = config.value) {
  if (loginPending.value) { paint('auth_pending', 'Conclua o login iniciado pelo Azure CLI.'); return; }
  paint('checking', 'Validando a sessão e o acesso às iterações da equipe.');
  try {
    const result = await postJson<{ state: string; detail: string; user_name?: string }>('/api/connection', values);
    paint(result.state, result.detail, result.user_name || '');
  } catch (cause) { paint('error', cause instanceof Error ? cause.message : 'Falha ao verificar acesso.'); }
  clearTimeout(connectionTimer); connectionTimer = setTimeout(() => { if (document.visibilityState === 'visible') void checkConnection(); }, 60_000);
}
async function refreshStatus() {
  try {
    const result = await getJson<StatusResponse>('/api/status');
    config.value = { ...defaultConfig, ...result.config };
    if (!result.az_available) paint('cli_missing', 'Instale o Azure CLI neste ambiente para acessar o Azure Boards.');
    else if (!config.value.organization || !config.value.project || !config.value.team) paint('configure', 'Informe organização, projeto e equipe em Configurações.');
    else void checkConnection(config.value);
    ready.value = true;
    void pollAuth();
  } catch (cause) { paint('error', cause instanceof Error ? cause.message : 'Falha ao carregar aplicação.'); ready.value = true; }
}
async function pollAuth() {
  try {
    const { auth } = await getJson<StatusResponse>('/api/status');
    if (loginStarted.value && (auth.running || auth.output)) authOutput.value = auth.output || '';
    if (loginPending.value && !auth.running && auth.success !== null && !authHandled.value) {
      authHandled.value = true; loginPending.value = false;
      if (auth.success) { await checkConnection(); }
      else if (auth.output.includes('53003')) paint('login_blocked', 'A política de acesso da organização bloqueou o login. Veja os detalhes em Configurações.');
      else paint('auth_failed', 'Consulte os detalhes do Azure CLI em Configurações e tente novamente.');
    }
  } catch { /* próxima consulta verifica o estado atual */ }
  authTimer = setTimeout(() => { void pollAuth(); }, 1600);
}
async function startLogin() {
  page.value = 'settings'; loginPending.value = true; loginStarted.value = true; authHandled.value = false;
  authOutput.value = 'Aguardando o Azure CLI iniciar a autenticação...'; paint('auth_pending', 'Conclua o login iniciado pelo Azure CLI.');
  try { await postJson('/api/login', config.value); }
  catch (cause) { loginPending.value = false; paint('error', cause instanceof Error ? cause.message : 'Falha ao iniciar login.'); }
}
function handleConnectionAction() {
  if (connectionState.value === 'login_required') void startLogin();
  else if (['configure', 'cli_missing', 'permission_denied', 'login_blocked', 'auth_failed'].includes(connectionState.value)) page.value = 'settings';
  else void checkConnection();
}
function settingsSaved(value: AppConfig) { config.value = { ...value }; void checkConnection(config.value); }
function updateSensitive(event: StorageEvent) { if (event.key === 'show-sensitive-commands') showSensitive.value = event.newValue === 'true'; }
async function pollVersion() {
  try {
    const version = JSON.stringify(await getJson('/api/version'));
    if (currentVersion && version !== currentVersion) { window.location.reload(); return; }
    currentVersion = version;
  } catch { /* mantém a tela enquanto o servidor reinicia */ }
  versionTimer = setTimeout(() => { void pollVersion(); }, 1500);
}
function onVisible() { if (document.visibilityState === 'visible') void checkConnection(); }
onMounted(() => { void refreshStatus(); void pollVersion(); window.addEventListener('storage', updateSensitive); document.addEventListener('visibilitychange', onVisible); });
onBeforeUnmount(() => { clearTimeout(connectionTimer); clearTimeout(authTimer); clearTimeout(versionTimer); window.removeEventListener('storage', updateSensitive); document.removeEventListener('visibilitychange', onVisible); });
</script>

<template>
  <div class="layout">
    <aside class="sidebar">
      <div class="brand">
        Azure Sprint Planner<small>Azure DevOps Boards</small>
      </div>
      <nav aria-label="Menu principal">
        <button
          v-for="item in [{ id: 'sprints', label: 'Sprints do time' }, { id: 'duplicate', label: 'Duplicar Sprint' }, { id: 'settings', label: 'Configurações' }]"
          :key="item.id"
          type="button"
          class="nav-item"
          :data-page="item.id"
          :class="{ active: page === item.id }"
          :aria-current="page === item.id ? 'page' : undefined"
          @click="page = item.id"
        >
          {{ item.label }}
        </button>
      </nav>
    </aside>
    <main>
      <ConnectionBar
        :state="connectionState"
        :title="connectionTitle"
        :detail="connectionDetail"
        :user-name="userName"
        :action="connectionActionLabel"
        :disabled="actionDisabled"
        @action="handleConnectionAction"
      />
      <div
        v-if="!ready"
        class="card loading"
        role="status"
      >
        <span
          class="spinner"
          aria-hidden="true"
        />Carregando configurações locais…
      </div>
      <template v-else>
        <TeamSprintsPage
          v-show="page === 'sprints'"
          :config="config"
          :active="page === 'sprints'"
        />
        <DuplicateSprintPage
          v-show="page === 'duplicate'"
          :config="config"
          :active="page === 'duplicate'"
        />
        <SettingsPage
          v-show="page === 'settings'"
          :config="config"
          :auth-output="authOutput"
          :active="page === 'settings'"
          @saved="settingsSaved"
          @login="startLogin"
          @sensitive-change="showSensitive = $event"
        />
      </template>
    </main>
  </div>
  <CommandConsole :show-sensitive="showSensitive" />
</template>
