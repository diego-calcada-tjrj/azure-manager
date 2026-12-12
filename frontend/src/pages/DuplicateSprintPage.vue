<script setup lang="ts">
import { useTemplateRef, watchEffect } from 'vue';
import WorkItemList from '../components/WorkItemList.vue';
import { useDuplicateSprint } from '../composables/useDuplicateSprint';
import type { AppConfig } from '../types';

const props = defineProps<{ config: AppConfig; active: boolean }>();
const {
  iterations, originId, destinationId, selectedIds, assignedOnly,
  loadingIterations, loadingItems, creating, status, statusKind, error,
  previewOpen, createStatus, partialFailure, taskType, displayed,
  selectedItems, allChecked, someChecked, canPreview, countLabel,
  selectItem, toggleAll, setAssignedOnly, setOrigin, setDestination, openPreview, createItems,
  iterationLabel,
} = useDuplicateSprint(() => props.config, () => props.active);
const selectAllInput = useTemplateRef<HTMLInputElement>('selectAll');
watchEffect(() => {
  if (selectAllInput.value) selectAllInput.value.indeterminate = someChecked.value;
});
</script>

<template>
  <section id="page-duplicate" class="page">
    <div class="page-heading">
      <h1>Duplicar Sprint</h1>
      <p>Selecione itens da Sprint de origem para criar cópias na Sprint de destino.</p>
    </div>

    <div class="card">
      <div class="duplicate-toolbar">
        <label for="duplicate-origin">Origem
          <select
            id="duplicate-origin"
            :value="originId"
            :disabled="loadingIterations || loadingItems"
            @change="setOrigin(($event.target as HTMLSelectElement).value)"
          >
            <option value="" disabled>Selecione uma Sprint</option>
            <option v-for="sprint in iterations" :key="sprint.id" :value="sprint.id">
              {{ iterationLabel(sprint) }}
            </option>
          </select>
        </label>
        <label for="duplicate-destination">Destino
          <select
            id="duplicate-destination"
            :value="destinationId"
            :disabled="loadingIterations"
            @change="setDestination(($event.target as HTMLSelectElement).value)"
          >
            <option value="" disabled>Selecione uma Sprint</option>
            <option v-for="sprint in iterations" :key="sprint.id" :value="sprint.id">
              {{ iterationLabel(sprint) }}
            </option>
          </select>
        </label>
      </div>

      <label class="duplicate-filter">
        <input
          id="duplicate-assigned-only"
          :checked="assignedOnly"
          type="checkbox"
          @change="setAssignedOnly(($event.target as HTMLInputElement).checked)"
        >
        <span>Somente atribuídos a mim</span>
      </label>

      <div class="duplicate-actions">
        <span id="duplicate-count" class="duplicate-selection-count" aria-live="polite">{{ countLabel }}</span>
        <button id="duplicate-preview-button" class="primary" type="button" :disabled="!canPreview" @click="openPreview">
          Pré-visualizar
        </button>
      </div>
      <p class="helper" style="margin:10px 0 0">
        Selecionar um PBI marca todas as Tasks do grupo. Selecionar uma Task marca o PBI sem alterar as Tasks irmãs.
      </p>
      <p id="duplicate-status" class="status" :class="statusKind" role="status" aria-live="polite">{{ status }}</p>
      <p v-if="displayed.contextParentIds.size" id="duplicate-parent-context-banner" class="duplicate-context-notice" role="status">
        Um PBI pai aparece como contexto porque há uma Task atribuída a você neste grupo.
      </p>

      <label class="duplicate-select-all">
        <input
          id="duplicate-select-all"
          ref="selectAll"
          type="checkbox"
          :checked="allChecked"
          :disabled="!displayed.items.length || loadingItems || creating"
          @change="toggleAll(($event.target as HTMLInputElement).checked)"
        >
        <span>Selecionar Todos</span>
      </label>

      <div id="duplicate-list" class="duplicate-list" role="list" aria-label="Work items da Sprint de origem">
        <div v-if="loadingItems" class="duplicate-empty" role="status">
          <span class="loading"><span class="spinner" aria-hidden="true" />Carregando work items…</span>
        </div>
        <p v-else-if="error" class="duplicate-empty" role="alert">{{ error }}</p>
        <WorkItemList
          v-else
          :items="displayed.items"
          :task-type="taskType"
          :selected-ids="selectedIds"
          :context-parent-ids="displayed.contextParentIds"
          show-header
          :empty-message="assignedOnly ? 'Nenhum work item atribuído a você nesta Sprint e área.' : 'Nenhum work item encontrado nesta Sprint e área.'"
          @toggle="selectItem"
        />
      </div>
    </div>

    <dialog v-if="previewOpen" open class="duplicate-dialog" role="dialog" aria-modal="true" aria-label="Pré-visualização">
      <div class="duplicate-dialog-head">
        <h2>Pré-visualização</h2>
        <span class="status">{{ selectedItems.length }} selecionado{{ selectedItems.length === 1 ? '' : 's' }}</span>
      </div>
      <div class="duplicate-dialog-body">
        <p class="duplicate-preview-meta">Destino: {{ iterations.find(item => item.id === destinationId) && iterationLabel(iterations.find(item => item.id === destinationId)!) }}. Os itens serão criados com estado padrão do Azure Boards.</p>
        <div class="duplicate-preview-list" role="list" aria-label="Itens selecionados para duplicação">
          <WorkItemList :items="selectedItems" :task-type="taskType" preview />
        </div>
        <p class="status" role="status" aria-live="polite">{{ createStatus }}</p>
      </div>
      <div class="duplicate-dialog-foot">
        <button class="secondary" type="button" :disabled="creating" @click="previewOpen = false">Cancelar</button>
        <button class="primary" type="button" :disabled="creating || partialFailure" @click="createItems">Criar WI’s</button>
      </div>
    </dialog>
  </section>
</template>
