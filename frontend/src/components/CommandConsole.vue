<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { getJson, postJson } from '../services/api';
import type { CommandEntry } from '../types';

const props = defineProps<{ showSensitive: boolean }>();
const commands = ref<CommandEntry[]>([]);
const expanded = ref(false);
const copyFeedback = ref<Record<number, string>>({});
let pollTimer: ReturnType<typeof setTimeout> | undefined;
let lastSnapshot = '';

watch(() => props.showSensitive, () => { lastSnapshot = ''; });

async function poll(): Promise<void> {
  try {
    const query = props.showSensitive ? '?show_sensitive=1' : '';
    const result = await getJson<{ commands: CommandEntry[] }>(`/api/commands${query}`);
    const snapshot = JSON.stringify(result.commands);
    if (snapshot !== lastSnapshot) {
      lastSnapshot = snapshot;
      commands.value = result.commands;
    }
  } catch {
    // A later poll will surface the current command state if the API returns.
  }
  pollTimer = setTimeout(poll, 1200);
}

async function clear(): Promise<void> {
  try {
    await postJson('/api/commands/clear');
    lastSnapshot = '';
    commands.value = [];
  } catch {
    // The command history remains visible when clearing fails.
  }
}

async function copyResponse(command: CommandEntry): Promise<void> {
  if (!command.response) return;
  try {
    await navigator.clipboard.writeText(command.response);
    copyFeedback.value = { ...copyFeedback.value, [command.id]: 'Retorno copiado.' };
  } catch {
    copyFeedback.value = { ...copyFeedback.value, [command.id]: 'Não foi possível copiar. Verifique a permissão da área de transferência.' };
  }
}

function time(value: string): string {
  return new Date(value).toLocaleTimeString('pt-BR');
}

function statusLabel(status: string): string {
  return ({ running: 'Executando', success: 'Concluído', error: 'Falhou' } as Record<string, string>)[status] || status;
}

onMounted(() => { void poll(); });
onBeforeUnmount(() => { if (pollTimer) clearTimeout(pollTimer); });
</script>

<template>
  <section
    id="command-dock"
    class="command-dock"
    :aria-expanded="expanded"
    aria-label="Console de comandos em segundo plano"
  >
    <div class="command-head">
      <span
        class="command-indicator"
        :class="{ running: commands.some(command => command.status === 'running') }"
        aria-hidden="true"
      />
      <span class="command-title">Console de execução</span>
      <span
        id="command-count"
        class="command-count"
      >{{ commands.length }} comando{{ commands.length === 1 ? '' : 's' }}{{ commands.some(command => command.status === 'running') ? ' · em execução' : '' }}</span>
      <button
        id="command-clear"
        class="command-clear"
        type="button"
        title="Limpar histórico do console"
        @click="clear"
      >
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
        <span class="command-toggle-label">{{ expanded ? 'Recolher' : 'Expandir' }}</span><span
          class="command-chevron"
          aria-hidden="true"
        >▲</span>
      </button>
    </div>
    <div
      id="command-body"
      class="command-body"
      :hidden="!expanded"
    >
      <div
        v-if="commands.length === 0"
        id="command-content"
        class="command-empty"
      >
        Nenhum comando executado nesta sessão.
      </div>
      <table
        v-else
        id="command-content"
        class="command-table"
      >
        <thead><tr><th>Horário</th><th>Comando</th><th>Estado</th><th>Duração</th><th>Resultado</th></tr></thead>
        <tbody>
          <template
            v-for="command in [...commands].reverse()"
            :key="command.id"
          >
            <tr>
              <td>{{ time(command.timestamp) }}</td>
              <td class="cmd">
                {{ command.command }}
              </td>
              <td>
                <span
                  class="command-state"
                  :class="command.status"
                >{{ statusLabel(command.status) }}</span>
              </td>
              <td>{{ command.duration_ms === null ? '—' : `${(command.duration_ms / 1000).toFixed(1)} s` }}</td>
              <td>{{ command.result }}</td>
            </tr>
            <tr
              v-if="command.has_response"
              class="command-response-row"
            >
              <td colspan="5">
                <details class="command-response">
                  <summary>Ver retorno da API</summary>
                  <template v-if="command.response !== undefined">
                    <button
                      class="command-copy"
                      type="button"
                      title="Copiar retorno"
                      aria-label="Copiar retorno"
                      @click.prevent="copyResponse(command)"
                    >
                      <svg
                        viewBox="0 0 20 20"
                        aria-hidden="true"
                      ><rect
                        x="7"
                        y="3"
                        width="10"
                        height="12"
                        rx="1.5"
                      /><path d="M13 15v2H4a1 1 0 0 1-1-1V6h2" /></svg>
                    </button>
                    <span
                      class="command-copy-feedback"
                      role="status"
                      aria-live="polite"
                    >{{ copyFeedback[command.id] }}</span>
                    <pre>{{ command.response }}</pre>
                  </template>
                  <p
                    v-else
                    class="command-response-hint"
                  >
                    Ative “Exibir informações sensíveis no console” em Configurações para revelar o retorno.
                  </p>
                </details>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
  </section>
</template>
