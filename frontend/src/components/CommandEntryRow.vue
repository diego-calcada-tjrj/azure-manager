<script setup lang="ts">
import { ref } from 'vue';
import type { CommandEntry } from '../types';

defineProps<{ command: CommandEntry }>();
const copied = ref('');
const labels: Record<CommandEntry['status'], string> = {
  running: 'Executando', success: 'Concluído', error: 'Falhou',
};

async function copyResponse(command: CommandEntry) {
  if (!command.response) return;
  try {
    await navigator.clipboard.writeText(command.response);
    copied.value = 'Retorno copiado.';
  } catch {
    copied.value = 'Não foi possível copiar. Verifique a permissão da área de transferência.';
  }
}
</script>

<template>
  <tr>
    <td>{{ new Date(command.timestamp).toLocaleTimeString('pt-BR') }}</td>
    <td class="cmd">{{ command.command }}</td>
    <td><span class="command-state" :class="command.status">{{ labels[command.status] }}</span></td>
    <td>{{ command.duration_ms === null ? '—' : `${(command.duration_ms / 1000).toFixed(1)} s` }}</td>
    <td>{{ command.result }}</td>
  </tr>
  <tr v-if="command.has_response" class="command-response-row">
    <td colspan="5">
      <details class="command-response">
        <summary>Ver retorno da API</summary>
        <template v-if="command.response !== undefined">
          <button class="command-copy" type="button" title="Copiar retorno" aria-label="Copiar retorno" @click.prevent="copyResponse(command)">
            <svg viewBox="0 0 20 20" aria-hidden="true"><rect x="7" y="3" width="10" height="12" rx="1.5" /><path d="M13 15v2H4a1 1 0 0 1-1-1V6h2" /></svg>
          </button>
          <span class="command-copy-feedback" role="status" aria-live="polite">{{ copied }}</span>
          <pre>{{ command.response }}</pre>
        </template>
        <p v-else class="command-response-hint">
          Ative “Exibir informações sensíveis no console” em Configurações para revelar o retorno.
        </p>
      </details>
    </td>
  </tr>
</template>
