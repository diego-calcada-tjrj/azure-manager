<script setup lang="ts">
import type { ConnectionState } from '../types';

defineProps<{
  state: ConnectionState;
  title: string;
  detail: string;
  userName: string;
  action: string;
  disabled: boolean;
}>();

const emit = defineEmits<{ action: [] }>();
</script>

<template>
  <div
    id="connection-bar"
    class="connection-bar"
    :data-state="state"
    role="status"
    aria-live="polite"
  >
    <span
      class="connection-dot"
      aria-hidden="true"
    />
    <span class="connection-copy">
      <strong id="connection-title">{{ state === 'connected' && userName ? `Conectado ao Azure Boards · ${userName}` : title }}</strong>
      <small id="connection-detail">{{ detail }}</small>
    </span>
    <button
      id="connection-action"
      class="quiet"
      type="button"
      :disabled="disabled"
      @click="emit('action')"
    >
      {{ action }}
    </button>
  </div>
</template>
