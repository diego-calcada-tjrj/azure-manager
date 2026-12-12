<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { postJson } from '../services/api';
import { formatCompactDate } from '../services/format';
import type { AppConfig, Sprint, WorkItem } from '../types';

const props = defineProps<{ config: AppConfig; active: boolean }>();
const iterations = ref<Sprint[]>([]);
const originId = ref(''); const destinationId = ref('');
const items = ref<WorkItem[]>([]); const selected = ref(new Set<string>());
const assignedOnly = ref(true); const loadingIterations = ref(false); const loadingItems = ref(false); const creating = ref(false);
const status = ref(''); const statusKind = ref(''); const error = ref(''); const previewOpen = ref(false); const createStatus = ref(''); const partialFailure = ref(false);
const taskType = computed(() => props.config.task_type.toLocaleLowerCase('pt-BR'));
const visible = computed(() => assignedOnly.value ? items.value.filter(item => item.assigned_to_me) : items.value);
const byId = computed(() => new Map(items.value.map(item => [String(item.id), item])));
const contextParents = computed(() => {
  const ids = new Set<string>();
  if (assignedOnly.value) for (const task of visible.value) if (task.type.toLocaleLowerCase('pt-BR') === taskType.value) {
    const parent = byId.value.get(String(task.parent ?? ''));
    if (parent && !parent.assigned_to_me) ids.add(String(parent.id));
  }
  return ids;
});
const displayed = computed(() => {
  const result = new Map(visible.value.map(item => [String(item.id), item]));
  for (const task of visible.value) if (task.type.toLocaleLowerCase('pt-BR') === taskType.value) {
    const parent = byId.value.get(String(task.parent ?? '')); if (parent) result.set(String(parent.id), parent);
  }
  return [...result.values()];
});
const groups = computed(() => {
  const parents = displayed.value.filter(item => item.type.toLocaleLowerCase('pt-BR') !== taskType.value);
  const children = new Map<string, WorkItem[]>(); const unmatched: WorkItem[] = [];
  for (const task of displayed.value.filter(item => item.type.toLocaleLowerCase('pt-BR') === taskType.value)) {
    const parentId = String(task.parent ?? '');
    if (parents.some(parent => String(parent.id) === parentId)) children.set(parentId, [...(children.get(parentId) || []), task]);
    else unmatched.push(task);
  }
  return { parents, children, unmatched };
});
const previewItems = computed(() => {
  const included = items.value.filter(item => selected.value.has(String(item.id)));
  const ids = new Set(included.map(item => String(item.id)));
  for (const task of included) { const parent = byId.value.get(String(task.parent ?? '')); if (parent) ids.add(String(parent.id)); }
  return items.value.filter(item => ids.has(String(item.id)));
});
const previewGroups = computed(() => {
  const parents = previewItems.value.filter(item => item.type.toLocaleLowerCase('pt-BR') !== taskType.value);
  const children = new Map<string, WorkItem[]>(); const loose: WorkItem[] = [];
  for (const item of previewItems.value.filter(row => row.type.toLocaleLowerCase('pt-BR') === taskType.value)) {
    const parentId = String(item.parent ?? '');
    if (parents.some(parent => String(parent.id) === parentId)) children.set(parentId, [...(children.get(parentId) || []), item]);
    else loose.push(item);
  }
  return { parents, children, loose };
});
const allChecked = computed(() => displayed.value.length > 0 && displayed.value.every(item => selected.value.has(String(item.id))));
const someChecked = computed(() => displayed.value.some(item => selected.value.has(String(item.id))) && !allChecked.value);
const canPreview = computed(() => selected.value.size > 0 && originId.value && destinationId.value && originId.value !== destinationId.value && !loadingItems.value && !creating.value);

function setStatus(message: string, kind = '') { status.value = message; statusKind.value = kind; }
function iterationLabel(item: Sprint) { return `${item.name} · ${formatCompactDate(item.start)}${item.finish ? ` a ${formatCompactDate(item.finish)}` : ''}${item.position === 'current' ? '   •   SPRINT ATUAL' : ''}`; }
async function loadItems() {
  items.value = []; selected.value = new Set(); error.value = '';
  if (!originId.value) return;
  loadingItems.value = true; setStatus('Consultando os itens da Sprint de origem…');
  try {
    const result = await postJson<{ items: WorkItem[] }>('/api/duplicate/items', { ...props.config, origin_iteration_id: originId.value });
    items.value = result.items || [];
    updateLoadedMessage();
  } catch (cause) { error.value = cause instanceof Error ? cause.message : 'Falha ao carregar work items.'; setStatus(error.value, 'error'); }
  finally { loadingItems.value = false; }
}
function updateLoadedMessage() {
  const count = visible.value.length; const singular = count === 1;
  setStatus(`${count} work item${singular ? '' : 's'} carregado${singular ? '' : 's'}${assignedOnly.value ? `, atribuíd${singular ? 'o' : 'os'} a você` : ''}.`, 'ok');
}
async function loadIterations() {
  loadingIterations.value = true; setStatus('Carregando iterações da equipe…');
  try {
    const result = await postJson<{ iterations: Sprint[] }>('/api/duplicate/iterations', props.config);
    iterations.value = result.iterations || [];
    if (!iterations.value.length) throw new Error('Nenhuma iteração disponível para a equipe configurada.');
    const current = iterations.value.findIndex(item => item.position === 'current');
    originId.value = iterations.value[current >= 0 ? current : 0].id;
    destinationId.value = (iterations.value.slice(current + 1).find(item => item.position !== 'current') || iterations.value.find(item => item.id !== originId.value))?.id || '';
    if (!destinationId.value) setStatus('A equipe não possui outra Sprint para destino.', 'error');
  } catch (cause) { setStatus(cause instanceof Error ? cause.message : 'Falha ao carregar iterações.', 'error'); }
  finally { loadingIterations.value = false; }
}
function selectItem(item: WorkItem, checked: boolean) {
  const next = new Set(selected.value); const id = String(item.id); const isTask = item.type.toLocaleLowerCase('pt-BR') === taskType.value;
  if (isTask) {
    if (checked) { next.add(id); const parent = byId.value.get(String(item.parent ?? '')); if (parent) next.add(String(parent.id)); }
    else next.delete(id);
  } else {
    if (checked) next.add(id); else next.delete(id);
    for (const task of items.value.filter(row => row.type.toLocaleLowerCase('pt-BR') === taskType.value && String(row.parent ?? '') === id)) {
      if (checked) next.add(String(task.id)); else next.delete(String(task.id));
    }
  }
  selected.value = next;
}
function toggleAll(checked: boolean) { selected.value = checked ? new Set([...selected.value, ...displayed.value.map(item => String(item.id))]) : new Set(); }
watch(() => props.config, async () => { if (props.active) await loadIterations(); }, { deep: true });
watch(() => props.active, async active => { if (active && !iterations.value.length) await loadIterations(); });
watch(assignedOnly, () => { selected.value = new Set(); updateLoadedMessage(); });
watch(originId, async (value, previous) => { if (value && previous && value !== previous) await loadItems(); });

function openPreview() { if (canPreview.value) { createStatus.value = ''; partialFailure.value = false; previewOpen.value = true; } }
async function createItems() {
  if (creating.value || partialFailure.value) return;
  creating.value = true; createStatus.value = 'Criando work items no Azure Boards…';
  try {
    const result = await postJson<{ complete: boolean; created: { id: number }[]; destination: Sprint; error?: string }>('/api/duplicate/create', {
      ...props.config, origin_iteration_id: originId.value, destination_iteration_id: destinationId.value,
      work_item_ids: [...selected.value],
    });
    if (!result.complete) { partialFailure.value = (result.created || []).length > 0; createStatus.value = result.error || 'Falha parcial ao criar itens.'; return; }
    previewOpen.value = false; selected.value = new Set(); setStatus(`${result.created.length} work item(ns) criado(s) na Sprint ${result.destination.name}.`, 'ok');
  } catch (cause) { partialFailure.value = true; createStatus.value = `Não foi possível confirmar o resultado da solicitação. Verifique os work items na Sprint de destino antes de tentar novamente. ${cause instanceof Error ? cause.message : ''}`; }
  finally { creating.value = false; }
}
</script>

<template>
  <section
    id="page-duplicate"
    class="page"
  >
    <div class="page-heading">
      <h1>Duplicar Sprint</h1><p>Selecione itens da Sprint de origem para criar cópias na Sprint de destino.</p>
    </div>
    <div class="card">
      <div class="duplicate-toolbar">
        <label for="duplicate-origin">Origem<select
          id="duplicate-origin"
          v-model="originId"
          :disabled="loadingIterations || loadingItems"
        ><option
          value=""
          disabled
        >Selecione uma Sprint</option><option
          v-for="sprint in iterations"
          :key="sprint.id"
          :value="sprint.id"
        >{{ iterationLabel(sprint) }}</option></select></label><label for="duplicate-destination">Destino<select
          id="duplicate-destination"
          v-model="destinationId"
          :disabled="loadingIterations"
        ><option
          value=""
          disabled
        >Selecione uma Sprint</option><option
          v-for="sprint in iterations"
          :key="sprint.id"
          :value="sprint.id"
        >{{ iterationLabel(sprint) }}</option></select></label>
      </div>
      <label class="duplicate-filter"><input
        id="duplicate-assigned-only"
        v-model="assignedOnly"
        type="checkbox"
      ><span>Somente atribuídos a mim</span></label>
      <div class="duplicate-actions">
        <span
          id="duplicate-count"
          class="duplicate-selection-count"
          aria-live="polite"
        >{{ selected.size }} item{{ selected.size === 1 ? '' : 's' }} selecionado{{ selected.size === 1 ? '' : 's' }}</span><button
          id="duplicate-preview-button"
          class="primary"
          type="button"
          :disabled="!canPreview"
          @click="openPreview"
        >
          Pré-visualizar
        </button>
      </div>
      <p
        class="helper"
        style="margin:10px 0 0"
      >
        Selecionar um PBI marca todas as Tasks do grupo. Selecionar uma Task marca o PBI sem alterar as Tasks irmãs.
      </p>
      <div
        id="duplicate-status"
        class="status"
        :class="statusKind"
        role="status"
        aria-live="polite"
        style="display:block;margin-top:8px"
      >
        {{ status }}
      </div>
      <div
        v-if="contextParents.size"
        id="duplicate-parent-context-banner"
        class="duplicate-context-notice"
        role="status"
      >
        Um PBI pai aparece como contexto porque há uma Task atribuída a você neste grupo.
      </div>
      <label class="duplicate-select-all"><input
        id="duplicate-select-all"
        :ref="el => { if (el) (el as HTMLInputElement).indeterminate = someChecked }"
        type="checkbox"
        :checked="allChecked"
        :disabled="displayed.length === 0 || loadingItems || creating"
        @change="toggleAll(($event.target as HTMLInputElement).checked)"
      ><span>Selecionar Todos</span></label>
      <div
        id="duplicate-list"
        class="duplicate-list"
        role="list"
        aria-label="Work items da Sprint de origem"
      >
        <div
          v-if="loadingItems"
          class="duplicate-empty"
        >
          <span class="loading"><span
            class="spinner"
            aria-hidden="true"
          />Carregando work items…</span>
        </div>
        <div
          v-else-if="error"
          class="duplicate-empty"
          role="alert"
        >
          {{ error }}
        </div>
        <template v-else-if="displayed.length">
          <div
            class="duplicate-list-head"
            aria-hidden="true"
          >
            <span /><span>Número</span><span>Título</span><span>Status</span><span>Responsável</span>
          </div>
          <div
            v-for="parent in groups.parents"
            :key="String(parent.id)"
            class="duplicate-group"
            role="group"
            :aria-label="`${parent.type} #${parent.id} ${parent.title}`"
          >
            <div
              class="duplicate-row"
              :class="{ 'duplicate-context-parent': contextParents.has(String(parent.id)) }"
              role="listitem"
              :data-item-id="String(parent.id)"
            >
              <input
                type="checkbox"
                :data-work-item-id="String(parent.id)"
                :aria-label="`Selecionar ${parent.type} #${parent.id}: ${parent.title}`"
                :checked="selected.has(String(parent.id))"
                @change="selectItem(parent, ($event.target as HTMLInputElement).checked)"
              ><span class="id">#{{ parent.id }}</span><span class="duplicate-title parent">{{ parent.title }}</span><span class="duplicate-state">{{ parent.state || '—' }}</span><span class="duplicate-assignee">{{ parent.assigned_to || '—' }}</span>
            </div>
            <div
              v-if="groups.children.get(String(parent.id))?.length"
              class="duplicate-children"
              role="group"
              :aria-label="`Tasks de #${parent.id}`"
            >
              <div
                v-for="task in groups.children.get(String(parent.id))"
                :key="String(task.id)"
                class="duplicate-row"
                role="listitem"
                :data-item-id="String(task.id)"
              >
                <input
                  type="checkbox"
                  :data-work-item-id="String(task.id)"
                  :aria-label="`Selecionar ${task.type} #${task.id}: ${task.title}`"
                  :checked="selected.has(String(task.id))"
                  @change="selectItem(task, ($event.target as HTMLInputElement).checked)"
                ><span class="id">#{{ task.id }}</span><span class="duplicate-title">{{ task.title }}</span><span class="duplicate-state">{{ task.state || '—' }}</span><span class="duplicate-assignee">{{ task.assigned_to || '—' }}</span>
              </div>
            </div>
          </div>
          <div
            v-for="task in groups.unmatched"
            :key="String(task.id)"
            class="duplicate-row"
            role="listitem"
            :data-item-id="String(task.id)"
          >
            <input
              type="checkbox"
              :data-work-item-id="String(task.id)"
              :aria-label="`Selecionar ${task.type} #${task.id}: ${task.title}`"
              :checked="selected.has(String(task.id))"
              @change="selectItem(task, ($event.target as HTMLInputElement).checked)"
            ><span class="id">#{{ task.id }}</span><span class="duplicate-title">{{ task.title }}</span><span class="duplicate-state">{{ task.state || '—' }}</span><span class="duplicate-assignee">{{ task.assigned_to || '—' }}</span>
          </div>
        </template>
        <div
          v-else
          class="duplicate-empty"
        >
          {{ assignedOnly ? 'Nenhum work item atribuído a você nesta Sprint e área.' : 'Nenhum work item encontrado nesta Sprint e área.' }}
        </div>
      </div>
    </div>
    <dialog
      v-if="previewOpen"
      open
      class="duplicate-dialog"
      aria-labelledby="duplicate-preview-title"
      role="dialog"
      aria-modal="true"
      aria-label="Pré-visualização"
    >
      <div class="duplicate-dialog-head">
        <h2 id="duplicate-preview-title">
          Pré-visualização
        </h2><span class="status">{{ previewItems.length }} selecionado{{ previewItems.length === 1 ? '' : 's' }}</span>
      </div>
      <div class="duplicate-dialog-body">
        <p class="duplicate-preview-meta">
          Destino: {{ iterations.find(item => item.id === destinationId) ? iterationLabel(iterations.find(item => item.id === destinationId)!) : '' }}. Os itens serão criados com estado padrão do Azure Boards.
        </p>
        <div
          class="duplicate-preview-list"
          role="list"
          aria-label="Itens selecionados para duplicação"
        >
          <div
            v-for="parent in previewGroups.parents"
            :key="String(parent.id)"
            class="duplicate-group"
            role="group"
            :aria-label="`${parent.type} #${parent.id} ${parent.title}`"
          >
            <div
              class="duplicate-row"
              role="listitem"
              :data-item-id="String(parent.id)"
            >
              <span class="id">#{{ parent.id }}</span><span class="duplicate-title parent">{{ parent.title }}</span><span class="duplicate-state">{{ parent.state || '—' }}</span><span class="duplicate-assignee">{{ parent.assigned_to || '—' }}</span>
            </div>
            <div
              v-if="previewGroups.children.get(String(parent.id))?.length"
              class="duplicate-children"
              role="group"
              :aria-label="`Tasks de #${parent.id}`"
            >
              <div
                v-for="task in previewGroups.children.get(String(parent.id))"
                :key="String(task.id)"
                class="duplicate-row"
                role="listitem"
                :data-item-id="String(task.id)"
              >
                <span class="id">#{{ task.id }}</span><span class="duplicate-title">{{ task.title }}</span><span class="duplicate-state">{{ task.state || '—' }}</span><span class="duplicate-assignee">{{ task.assigned_to || '—' }}</span>
              </div>
            </div>
          </div>
          <div
            v-for="item in previewGroups.loose"
            :key="String(item.id)"
            class="duplicate-row"
            role="listitem"
            :data-item-id="String(item.id)"
          >
            <span class="id">#{{ item.id }}</span><span class="duplicate-title">{{ item.title }}</span><span class="duplicate-state">{{ item.state || '—' }}</span><span class="duplicate-assignee">{{ item.assigned_to || '—' }}</span>
          </div>
        </div><p
          class="status"
          role="status"
          aria-live="polite"
        >
          {{ createStatus }}
        </p>
      </div>
      <div class="duplicate-dialog-foot">
        <button
          class="secondary"
          type="button"
          :disabled="creating"
          @click="previewOpen = false"
        >
          Cancelar
        </button><button
          class="primary"
          type="button"
          :disabled="creating || partialFailure"
          @click="createItems"
        >
          Criar WI’s
        </button>
      </div>
    </dialog>
  </section>
</template>
