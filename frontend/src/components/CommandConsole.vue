<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import CommandEntryRow from './CommandEntryRow.vue';
import { getJson, postJson } from '../services/api';
import type { CommandEntry } from '../types';

const props = defineProps<{ showSensitive: boolean }>();
const commands = ref<CommandEntry[]>([]);
const expanded = ref(false);
let timer: ReturnType<typeof setTimeout> | undefined;
let lastSnapshot = '';

watch(() => props.showSensitive, () => { lastSnapshot = ''; });

async function poll() {
  try {
    const query = props.showSensitive ? '?show_sensitive=1' : '';
    const result = await getJson<{ commands: CommandEntry[] }>(`/api/commands${query}`);
    const snapshot = JSON.stringify(result.commands);
    if (snapshot !== lastSnapshot) {
      lastSnapshot = snapshot;
      commands.value = result.commands;
    }
  } catch { /* uma próxima consulta recupera o estado atual */ }
  timer = setTimeout(() => { void poll(); }, 1200);
}

async function clearHistory() {
  try {
    await postJson('/api/commands/clear');
    lastSnapshot = '';
    commands.value = [];
  } catch { /* mantém o histórico visível caso a limpeza falhe */ }
}

onMounted(() => { void poll(); });
onBeforeUnmount(() => clearTimeout(timer));
</script>

<template>
  <section
    id="command-dock"
    class="command-dock"
    :aria-expanded="expanded"
    aria-label="Console de comandos em segundo plano"
  >
    <div class="command-head">
      <span class="command-indicator" :class="{ running: commands.some(command => command.status === 'running') }" aria-hidden="true" />
      <span class="command-title">Console de execução</span>
      <span id="command-count" class="command-count">
        {{ commands.length }} comando{{ commands.length === 1 ? '' : 's' }}
        {{ commands.some(command => command.status === 'running') ? ' · em execução' : '' }}
      </span>
      <button id="command-clear" class="command-clear" type="button" title="Limpar histórico do console" @click="clearHistory">
        Limpar
      </button>
      <button
        id="command-toggle"
        class="command-toggle"
        type="button"
        aria-controls="command-body"
        :aria-expanded="expanded"
        @click="expanded = !expanded"
      >
        <span class="command-toggle-label">{{ expanded ? 'Recolher' : 'Expandir' }}</span>
        <span class="command-chevron" aria-hidden="true">▲</span>
      </button>
    </div>
    <div id="command-body" class="command-body" :hidden="!expanded">
      <div v-if="!commands.length" id="command-content" class="command-empty">
        Nenhum comando executado nesta sessão.
      </div>
      <table v-else id="command-content" class="command-table">
        <thead><tr><th>Horário</th><th>Comando</th><th>Estado</th><th>Duração</th><th>Resultado</th></tr></thead>
        <tbody>
          <CommandEntryRow v-for="command in [...commands].reverse()" :key="command.id" :command="command" />
        </tbody>
      </table>
    </div>
  </section>
</template>
