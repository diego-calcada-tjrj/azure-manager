<script setup lang="ts">
import type { WorkItem } from '../types';

defineProps<{
  item: WorkItem;
  selected: boolean;
  child?: boolean;
  context?: boolean;
  preview?: boolean;
}>();
const emit = defineEmits<{ toggle: [item: WorkItem, selected: boolean] }>();
</script>

<template>
  <div
    class="duplicate-row"
    :class="{ 'duplicate-context-parent': context }"
    role="listitem"
    :data-item-id="String(item.id)"
  >
    <input
      v-if="!preview"
      type="checkbox"
      :data-work-item-id="String(item.id)"
      :aria-label="`Selecionar ${item.type} #${item.id}: ${item.title}`"
      :checked="selected"
      @change="emit('toggle', item, ($event.target as HTMLInputElement).checked)"
    >
    <span class="id">#{{ item.id }}</span>
    <span class="duplicate-title" :class="{ parent: !child }">{{ item.title }}</span>
    <span class="duplicate-state">{{ item.state || '—' }}</span>
    <span class="duplicate-assignee">{{ item.assigned_to || '—' }}</span>
  </div>
</template>
