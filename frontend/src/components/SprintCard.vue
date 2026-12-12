<script setup lang="ts">
import { ref, watch } from 'vue';
import { postJson } from '../services/api';
import { formatDate } from '../services/format';
import type { AppConfig, Sprint, SprintCapacity } from '../types';

const props = defineProps<{ sprint: Sprint; config: AppConfig; expanded: boolean }>();
const emit = defineEmits<{ toggle: [id: string] }>();
const capacity = ref<SprintCapacity>();
const loading = ref(false);
const error = ref('');
const number = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 });
let capacityRequest = 0;

async function loadCapacity() {
  if (capacity.value || loading.value) return;
  const requestId = ++capacityRequest;
  loading.value = true;
  error.value = '';
  try {
    const result = await postJson<SprintCapacity>('/api/sprint-capacity', {
      ...props.config, iteration_id: props.sprint.id,
    });
    if (requestId === capacityRequest) capacity.value = result;
  } catch (cause) {
    if (requestId === capacityRequest) {
      error.value = cause instanceof Error ? cause.message : 'Falha ao consultar capacidade.';
    }
  } finally {
    if (requestId === capacityRequest) loading.value = false;
  }
}

watch(() => props.expanded, open => { if (open) void loadCapacity(); }, { immediate: true });
watch(() => props.config, () => {
  capacityRequest += 1;
  capacity.value = undefined;
  loading.value = false;
  if (props.expanded) void loadCapacity();
}, { deep: true });
</script>

<template>
  <article
    class="sprint-card"
    :class="sprint.position"
    role="listitem"
    :aria-label="`${sprint.name}, ${sprint.position === 'current' ? 'Sprint atual' : sprint.position === 'future' ? 'Próxima' : 'Anterior'}`"
  >
    <div class="sprint-card-content">
      <span class="sprint-badge" :class="sprint.position">
        {{ sprint.position === 'current' ? 'Sprint atual' : sprint.position === 'future' ? 'Próxima' : 'Anterior' }}
      </span>
      <h3>{{ sprint.name }}</h3>
      <p class="sprint-dates">
        <time :datetime="sprint.start">{{ formatDate(sprint.start) }}</time>
        <span>até</span>
        <time v-if="sprint.finish" :datetime="sprint.finish">{{ formatDate(sprint.finish) }}</time>
        <span v-else>Sem data final</span>
      </p>
      <p class="sprint-duration">
        {{ sprint.finish ? `${Math.floor((Date.parse(`${sprint.finish}T00:00:00Z`) - Date.parse(`${sprint.start}T00:00:00Z`)) / 86400000) + 1} dias` : 'Duração não informada' }}
      </p>
      <p v-if="sprint.position === 'current'" class="current-hint">Você está nesta Sprint</p>
      <button
        class="capacity-toggle"
        type="button"
        :aria-expanded="expanded"
        :aria-controls="`capacity-${sprint.id}`"
        @click="emit('toggle', sprint.id)"
      >{{ expanded ? 'Ocultar capacidade e dias de folga' : 'Ver capacidade e dias de folga' }}</button>
      <div
        v-if="expanded"
        :id="`capacity-${sprint.id}`"
        class="capacity-panel"
        role="region"
        :aria-label="`Capacidade e dias de folga de ${sprint.name}`"
      >
        <div v-if="loading" class="capacity-loading" role="status">
          <span class="spinner" aria-hidden="true" />Consultando Azure Boards…
        </div>
        <p v-else-if="error" class="capacity-error" role="alert">{{ error }}</p>
        <template v-else-if="capacity">
          <div class="capacity-grid">
            <div class="capacity-stat"><strong>{{ number.format(capacity.total_capacity_per_day) }}</strong><small>unidades de capacidade por dia</small></div>
            <div class="capacity-stat"><strong>{{ capacity.members_with_capacity }}</strong><small>pessoas com capacidade</small></div>
            <div class="capacity-stat"><strong>{{ capacity.total_individual_days_off }}</strong><small>dias de folga individuais no total</small></div>
          </div>
          <div class="team-days-off">
            <strong>Dias de folga do time</strong>
            <ul v-if="capacity.team_days_off.length">
              <li v-for="day in capacity.team_days_off" :key="`${day.start}-${day.end}`">
                {{ formatDate(day.start) }}<template v-if="day.end !== day.start"> até {{ formatDate(day.end) }}</template>
              </li>
            </ul>
            <p v-else>Nenhum dia de folga cadastrado para esta Sprint.</p>
          </div>
        </template>
      </div>
    </div>
  </article>
</template>
