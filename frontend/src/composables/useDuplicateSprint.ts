import { computed, ref, watch } from 'vue';
import { postJson } from '../services/api';
import { formatCompactDate } from '../services/format';
import { getDisplayedWorkItems } from '../services/work-items';
import type { AppConfig, Sprint, WorkItem } from '../types';

interface IterationsResponse { iterations: Sprint[] }
interface ItemsResponse { items: WorkItem[] }
interface CreateResponse {
  complete: boolean;
  created: Array<{ id: string | number }>;
  destination: Sprint;
  error?: string;
}

export function useDuplicateSprint(config: () => AppConfig, active: () => boolean) {
  const iterations = ref<Sprint[]>([]);
  const originId = ref('');
  const destinationId = ref('');
  const items = ref<WorkItem[]>([]);
  const selectedIds = ref(new Set<string>());
  const assignedOnly = ref(true);
  const loadingIterations = ref(false);
  const loadingItems = ref(false);
  const creating = ref(false);
  const status = ref('');
  const statusKind = ref('');
  const error = ref('');
  const previewOpen = ref(false);
  const createStatus = ref('');
  const partialFailure = ref(false);
  const taskType = computed(() => config().task_type.toLocaleLowerCase('pt-BR'));
  const displayed = computed(() => getDisplayedWorkItems(items.value, assignedOnly.value, taskType.value));
  const selectedItems = computed(() => items.value.filter(item => selectedIds.value.has(String(item.id))));
  const allChecked = computed(() => displayed.value.items.length > 0
    && displayed.value.items.every(item => selectedIds.value.has(String(item.id))));
  const someChecked = computed(() => displayed.value.items.some(item => selectedIds.value.has(String(item.id))) && !allChecked.value);
  const canPreview = computed(() => selectedIds.value.size > 0 && Boolean(originId.value && destinationId.value)
    && originId.value !== destinationId.value && !loadingItems.value && !creating.value);
  const countLabel = computed(() => {
    const count = selectedIds.value.size;
    return `${count} item${count === 1 ? '' : 's'} selecionado${count === 1 ? '' : 's'}`;
  });

  function setStatus(message: string, kind = '') {
    status.value = message;
    statusKind.value = kind;
  }

  function loadedMessage() {
    const count = items.value.filter(item => !assignedOnly.value || item.assigned_to_me).length;
    const plural = count !== 1;
    return `${count} work item${plural ? 's' : ''} carregado${plural ? 's' : ''}`
      + (assignedOnly.value ? `, atribuíd${plural ? 'os' : 'o'} a você` : '') + '.';
  }

  async function loadItems() {
    const sourceId = originId.value;
    items.value = [];
    selectedIds.value = new Set();
    error.value = '';
    if (!sourceId) return;

    loadingItems.value = true;
    setStatus('Consultando os itens da Sprint de origem…');
    try {
      const result = await postJson<ItemsResponse>('/api/duplicate/items', {
        ...config(), origin_iteration_id: sourceId,
      });
      if (sourceId !== originId.value) return;
      items.value = result.items ?? [];
      setStatus(loadedMessage(), 'ok');
    } catch (cause) {
      if (sourceId === originId.value) {
        error.value = cause instanceof Error ? cause.message : 'Falha ao carregar work items.';
        setStatus(error.value, 'error');
      }
    } finally {
      if (sourceId === originId.value) loadingItems.value = false;
    }
  }

  async function loadIterations() {
    loadingIterations.value = true;
    items.value = [];
    selectedIds.value = new Set();
    setStatus('Carregando iterações da equipe…');
    try {
      const result = await postJson<IterationsResponse>('/api/duplicate/iterations', config());
      iterations.value = result.iterations ?? [];
      if (!iterations.value.length) throw new Error('Nenhuma iteração disponível para a equipe configurada.');

      const currentIndex = iterations.value.findIndex(item => item.position === 'current');
      const origin = iterations.value[Math.max(currentIndex, 0)];
      originId.value = origin.id;
      destinationId.value = (iterations.value.slice(currentIndex + 1).find(item => item.position !== 'current')
        ?? iterations.value.find(item => item.id !== origin.id))?.id ?? '';
      if (!destinationId.value) {
        setStatus('A equipe não possui outra Sprint para destino.', 'error');
        return;
      }
      await loadItems();
    } catch (cause) {
      setStatus(cause instanceof Error ? cause.message : 'Falha ao carregar iterações.', 'error');
    } finally {
      loadingIterations.value = false;
    }
  }

  function selectItem(item: WorkItem, checked: boolean) {
    const next = new Set(selectedIds.value);
    const id = String(item.id);
    if (item.type.toLocaleLowerCase('pt-BR') === taskType.value) {
      if (checked) {
        next.add(id);
        const parent = items.value.find(row => String(row.id) === String(item.parent ?? ''));
        if (parent) next.add(String(parent.id));
      } else next.delete(id);
    } else {
      if (checked) next.add(id);
      else next.delete(id);
      for (const task of items.value.filter(row => row.type.toLocaleLowerCase('pt-BR') === taskType.value
        && String(row.parent ?? '') === id)) {
        if (checked) next.add(String(task.id));
        else next.delete(String(task.id));
      }
    }
    selectedIds.value = next;
  }

  function toggleAll(checked: boolean) {
    selectedIds.value = checked
      ? new Set([...selectedIds.value, ...displayed.value.items.map(item => String(item.id))])
      : new Set();
  }

  function setAssignedOnly(value: boolean) {
    assignedOnly.value = value;
    selectedIds.value = new Set();
    if (items.value.length) setStatus(loadedMessage(), 'ok');
  }

  function setOrigin(value: string) {
    if (originId.value === value) return;
    originId.value = value;
    void loadItems();
  }

  function setDestination(value: string) {
    destinationId.value = value;
    if (value === originId.value) setStatus('Origem e destino precisam ser Sprints diferentes.', 'error');
    else if (!loadingItems.value) setStatus('');
  }

  function openPreview() {
    if (!canPreview.value) return;
    createStatus.value = '';
    partialFailure.value = false;
    previewOpen.value = true;
  }

  async function createItems() {
    if (creating.value || partialFailure.value) return;
    creating.value = true;
    createStatus.value = 'Criando work items no Azure Boards…';
    try {
      const result = await postJson<CreateResponse>('/api/duplicate/create', {
        ...config(), origin_iteration_id: originId.value,
        destination_iteration_id: destinationId.value,
        work_item_ids: [...selectedIds.value],
      });
      if (!result.complete) {
        partialFailure.value = (result.created ?? []).length > 0;
        createStatus.value = result.error || 'Falha parcial ao criar itens.';
        return;
      }
      previewOpen.value = false;
      selectedIds.value = new Set();
      setStatus(`${result.created.length} work item(ns) criado(s) na Sprint ${result.destination.name}.`, 'ok');
    } catch (cause) {
      partialFailure.value = true;
      const message = cause instanceof Error ? cause.message : 'Falha desconhecida.';
      createStatus.value = `Não foi possível confirmar o resultado. Verifique os itens na Sprint de destino antes de tentar novamente. ${message}`;
    } finally {
      creating.value = false;
    }
  }

  watch([config, active], ([, isActive], [, wasActive]) => {
    if (isActive && (!wasActive || !iterations.value.length)) void loadIterations();
  }, { deep: true });

  return {
    iterations, originId, destinationId, items, selectedIds, assignedOnly,
    loadingIterations, loadingItems, creating, status, statusKind, error,
    previewOpen, createStatus, partialFailure, taskType, displayed,
    selectedItems, allChecked, someChecked, canPreview, countLabel,
    loadIterations, loadItems, selectItem, toggleAll, setAssignedOnly,
    setOrigin, setDestination, openPreview, createItems,
    iterationLabel: (item: Sprint) => `${item.name} · ${formatCompactDate(item.start)}`
      + (item.finish ? ` a ${formatCompactDate(item.finish)}` : '')
      + (item.position === 'current' ? '   •   SPRINT ATUAL' : ''),
  };
}
