<script setup lang="ts">
import { reactive, ref, watch } from 'vue';
import { postJson } from '../services/api';
import type { AppConfig } from '../types';
const props = defineProps<{ config: AppConfig; authOutput: string; active: boolean }>();
const emit = defineEmits<{ saved: [config: AppConfig]; login: []; sensitiveChange: [enabled: boolean] }>();
const fields = reactive({ ...props.config });
const status = ref('');
const statusKind = ref('');
const saving = ref(false);
const dark = ref(document.documentElement.dataset.theme === 'dark');
const showSensitive = ref(localStorage.getItem('show-sensitive-commands') === 'true');
watch(() => props.config, value => Object.assign(fields, value), { deep: true });
function toggleTheme() { const theme = dark.value ? 'dark' : 'light'; document.documentElement.dataset.theme = theme; localStorage.setItem('app-theme', theme); }
function toggleSensitive() { localStorage.setItem('show-sensitive-commands', String(showSensitive.value)); emit('sensitiveChange', showSensitive.value); }
async function save() {
  saving.value = true; status.value = ''; statusKind.value = '';
  try { const result = await postJson<{ config: AppConfig }>('/api/config', fields); Object.assign(fields, result.config); status.value = 'Configurações salvas.'; statusKind.value = 'ok'; emit('saved', result.config); }
  catch (cause) { status.value = cause instanceof Error ? cause.message : 'Falha ao salvar configurações.'; statusKind.value = 'error'; }
  finally { saving.value = false; }
}
</script>
<template>
  <section
    id="page-settings"
    class="page"
  >
    <div class="page-heading">
      <h1>Configurações</h1><p>Conexão com Azure Boards e área.</p>
    </div>
    <div class="card">
      <h2>Conexão e parâmetros</h2>
      <div class="grid">
        <div class="wide">
          <label for="organization">Organização (URL)</label><input
            id="organization"
            v-model="fields.organization"
            placeholder="https://dev.azure.com/sua-organizacao"
          >
        </div>
        <div>
          <label for="project">Projeto</label><input
            id="project"
            v-model="fields.project"
            placeholder="Nome do projeto"
          >
        </div>
        <div>
          <label for="team">Equipe</label><input
            id="team"
            v-model="fields.team"
            placeholder="Nome da equipe"
          >
        </div>
        <div>
          <label for="area">Area Path</label><input
            id="area"
            v-model="fields.area"
          >
        </div>
        <div>
          <label for="pbi_type">Tipo de PBI</label><input
            id="pbi_type"
            v-model="fields.pbi_type"
            placeholder="Product Backlog Item"
          >
        </div>
        <div>
          <label for="task_type">Tipo de Task</label><input
            id="task_type"
            v-model="fields.task_type"
            placeholder="Task"
          >
        </div>
      </div>
      <label class="theme-pref sensitive-pref"><input
        id="dark-theme"
        v-model="dark"
        type="checkbox"
        @change="toggleTheme"
      ><span>Usar tema escuro<small>Aplica a aparência escura neste navegador.</small></span></label>
      <label class="sensitive-pref"><input
        id="show-sensitive-commands"
        v-model="showSensitive"
        type="checkbox"
        @change="toggleSensitive"
      ><span>Exibir informações sensíveis no console<small>Mostra organização, projeto, consultas WIQL e retornos das APIs.</small></span></label>
      <div class="toolbar">
        <button
          id="save-settings"
          class="primary"
          type="button"
          :disabled="saving"
          @click="save"
        >
          Salvar configurações
        </button><button
          id="login"
          class="secondary"
          type="button"
          @click="emit('login')"
        >
          Entrar com Microsoft
        </button><span
          id="settings-status"
          class="status"
          :class="statusKind"
          role="status"
        >{{ status }}</span>
      </div>
      <div
        id="auth-box"
        :class="{ hidden: !authOutput }"
      >
        <p class="status">
          Conclua a autenticação ou o MFA na página aberta pelo Azure CLI. Se for solicitado um código de dispositivo, a instrução aparece abaixo:
        </p><pre id="auth-output">{{ authOutput }}</pre>
      </div>
    </div>
  </section>
</template>
