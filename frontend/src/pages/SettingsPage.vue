<script setup lang="ts">
import { reactive, ref, watch } from 'vue';
import { postJson } from '../services/api';
import { readBooleanPreference, writePreference } from '../services/preferences';
import type { AppConfig } from '../types';
const props = defineProps<{ config: AppConfig; authOutput: string }>();
const emit = defineEmits<{ saved: [config: AppConfig]; login: []; sensitiveChange: [enabled: boolean] }>();
const fields = reactive({ ...props.config });
const settingFields = [
  { key: 'organization', label: 'Organização (URL)', placeholder: 'https://dev.azure.com/sua-organizacao', wide: true },
  { key: 'project', label: 'Projeto', placeholder: 'Nome do projeto' },
  { key: 'team', label: 'Equipe', placeholder: 'Nome da equipe' },
  { key: 'area', label: 'Area Path' },
  { key: 'pbi_type', label: 'Tipo de PBI', placeholder: 'Product Backlog Item' },
  { key: 'task_type', label: 'Tipo de Task', placeholder: 'Task' },
] satisfies Array<{ key: keyof AppConfig; label: string; placeholder?: string; wide?: boolean }>;
const status = ref('');
const statusKind = ref('');
const saving = ref(false);
const dark = ref(document.documentElement.dataset.theme === 'dark');
const showSensitive = ref(readBooleanPreference('show-sensitive-commands'));
watch(() => props.config, value => Object.assign(fields, value), { deep: true });
function toggleTheme() { const theme = dark.value ? 'dark' : 'light'; document.documentElement.dataset.theme = theme; writePreference('app-theme', theme); }
function toggleSensitive() { writePreference('show-sensitive-commands', showSensitive.value); emit('sensitiveChange', showSensitive.value); }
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
        <div v-for="field in settingFields" :key="field.key" :class="{ wide: field.wide }">
          <label :for="field.key">{{ field.label }}</label>
          <input :id="field.key" v-model="fields[field.key]" :placeholder="field.placeholder">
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
