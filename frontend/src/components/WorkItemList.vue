<script setup lang="ts">
import { computed } from 'vue';
import { groupWorkItems } from '../services/work-items';
import type { WorkItem } from '../types';
import WorkItemRow from './WorkItemRow.vue';

const props = withDefaults(defineProps<{
  items: WorkItem[];
  taskType: string;
  selectedIds?: ReadonlySet<string>;
  contextParentIds?: ReadonlySet<string>;
  preview?: boolean;
  showHeader?: boolean;
  emptyMessage?: string;
}>(), {
  selectedIds: () => new Set(), contextParentIds: () => new Set(),
  preview: false, showHeader: false, emptyMessage: '',
});
const emit = defineEmits<{ toggle: [item: WorkItem, selected: boolean] }>();
const groups = computed(() => groupWorkItems(props.items, props.taskType));
function forwardToggle(item: WorkItem, selected: boolean) { emit('toggle', item, selected); }
</script>

<template>
  <div v-if="showHeader" class="duplicate-list-head" aria-hidden="true">
    <span /><span>Número</span><span>Título</span><span>Status</span><span>Responsável</span>
  </div>
  <div v-if="!items.length" class="duplicate-empty">{{ emptyMessage || 'Nenhum work item encontrado.' }}</div>
  <template v-else>
    <div
      v-for="parent in groups.parents"
      :key="String(parent.id)"
      class="duplicate-group"
      role="group"
      :aria-label="`${parent.type} #${parent.id} ${parent.title}`"
    >
      <WorkItemRow
        :item="parent"
        :selected="selectedIds.has(String(parent.id))"
        :context="contextParentIds.has(String(parent.id))"
        :preview="preview"
        @toggle="forwardToggle"
      />
      <div
        v-if="groups.children.get(String(parent.id))?.length"
        class="duplicate-children"
        role="group"
        :aria-label="`Tasks de #${parent.id}`"
      >
        <WorkItemRow
          v-for="task in groups.children.get(String(parent.id))"
          :key="String(task.id)"
          :item="task"
          :selected="selectedIds.has(String(task.id))"
          child
          :preview="preview"
          @toggle="forwardToggle"
        />
      </div>
    </div>
    <WorkItemRow
      v-for="item in groups.ungrouped"
      :key="String(item.id)"
      :item="item"
      :selected="selectedIds.has(String(item.id))"
      child
      :preview="preview"
      @toggle="forwardToggle"
    />
  </template>
</template>
