<script setup lang="ts">
import { onMounted, ref, watch } from 'vue';
import { postJson } from '../services/api';
import { formatDate } from '../services/format';
import type { AppConfig, Sprint } from '../types';

const props = defineProps<{ config: AppConfig; active: boolean }>();
const sprints = ref<Sprint[]>([]);
const status = ref('');
const error = ref('');
const loading = ref(false);
const count = ref('');
const capacities = ref<Record<string, any>>({});
const expanded = ref(new Set<string>());
let older = 3;
let newer = 3;
let hasNewer = true;

async function load(nextOlder = older, nextNewer = newer) {
  if (loading.value) return;
  loading.value = true; error.value = ''; status.value = 'Consultando iterações…';
  try {
    const result = await postJson<{ sprints: Sprint[]; total: number; has_newer: boolean }>('/api/sprints', { ...props.config, older: nextOlder, newer: nextNewer });
    sprints.value = result.sprints;
    older = nextOlder; newer = nextNewer; hasNewer = result.has_newer;
    count.value = `${result.sprints.length} de ${result.total} sprints`;
    status.value = 'Iterações carregadas.';
    const current = sprints.value.find(item => item.position === 'current');
    if (current) { expanded.value.add(current.id); void loadCapacity(current.id); }
  } catch (cause) { error.value = cause instanceof Error ? cause.message : 'Falha ao carregar iterações.'; status.value = error.value; }
  finally { loading.value = false; }
}

async function loadCapacity(id: string) {
  if (capacities.value[id]?.loading || capacities.value[id]?.loaded) return;
  capacities.value[id] = { loading: true };
  try { capacities.value[id] = { loaded: true, data: await postJson<any>('/api/sprint-capacity', { ...props.config, iteration_id: id }) }; }
  catch (cause) { capacities.value[id] = { error: cause instanceof Error ? cause.message : 'Falha ao consultar capacidade.' }; }
}
function toggleCapacity(item: Sprint) {
  if (expanded.value.has(item.id)) expanded.value.delete(item.id);
  else { expanded.value.add(item.id); void loadCapacity(item.id); }
  expanded.value = new Set(expanded.value);
}
watch(() => props.config, () => { if (props.active) void load(3, 3); }, { deep: true });
watch(() => props.active, active => { if (active && !sprints.value.length) void load(); });
onMounted(() => { if (props.active) void load(); });
</script>

<template>
  <section
    id="page-sprints"
    class="page"
  >
    <div class="page-heading">
      <h1>Sprints do time</h1><p>Consulte o calendário de iterações da equipe no Azure Boards.</p>
    </div>
    <div class="card">
      <div
        class="heading-actions"
        style="margin:0 0 14px"
      >
        <button
          id="refresh-sprints"
          class="secondary"
          type="button"
          :disabled="loading"
          @click="load()"
        >
          Atualizar iterações
        </button><span
          id="sprints-status"
          class="status"
          role="status"
          aria-live="polite"
        >{{ status }}</span><span
          id="sprints-count"
          class="status sprint-count"
        >{{ count }}</span>
      </div>
      <div
        v-if="loading"
        id="sprints-loading"
        class="loading"
        role="status"
      >
        <span
          class="spinner"
          aria-hidden="true"
        /><span>Carregando iterações do Azure Boards…</span>
      </div>
      <div
        id="sprints-table"
        class="timeline-scroll"
        role="region"
        aria-label="Linha do tempo de Sprints; use as setas esquerda e direita para navegar"
        tabindex="0"
        :aria-busy="loading"
      >
        <div
          id="sprints-timeline"
          class="sprint-timeline"
          role="list"
          aria-label="Sprints em ordem cronológica"
        >
          <article
            v-for="sprint in sprints"
            :key="sprint.id"
            class="sprint-card"
            :class="sprint.position"
            role="listitem"
            :aria-label="`${sprint.name}, ${sprint.position === 'current' ? 'Sprint atual' : sprint.position === 'future' ? 'Próxima' : 'Anterior'}`"
          >
            <div class="sprint-card-content">
              <span
                class="sprint-badge"
                :class="sprint.position"
              >{{ sprint.position === 'current' ? 'Sprint atual' : sprint.position === 'future' ? 'Próxima' : 'Anterior' }}</span><h3>{{ sprint.name }}</h3>
              <p class="sprint-dates">
                <time :datetime="sprint.start">{{ formatDate(sprint.start) }}</time><span>até</span><time
                  v-if="sprint.finish"
                  :datetime="sprint.finish"
                >{{ formatDate(sprint.finish) }}</time><span v-else>Sem data final</span>
              </p>
              <p class="sprint-duration">
                {{ sprint.finish ? `${Math.floor((Date.parse(`${sprint.finish}T00:00:00Z`) - Date.parse(`${sprint.start}T00:00:00Z`)) / 86400000) + 1} dias` : 'Duração não informada' }}
              </p>
              <p
                v-if="sprint.position === 'current'"
                class="current-hint"
              >
                Você está nesta Sprint
              </p>
              <button
                class="capacity-toggle"
                type="button"
                :aria-expanded="expanded.has(sprint.id)"
                :aria-controls="`capacity-${sprint.id}`"
                @click="toggleCapacity(sprint)"
              >
                {{ expanded.has(sprint.id) ? 'Ocultar capacidade e dias de folga' : 'Ver capacidade e dias de folga' }}
              </button>
              <div
                v-if="expanded.has(sprint.id)"
                :id="`capacity-${sprint.id}`"
                class="capacity-panel"
                role="region"
                :aria-label="`Capacidade e dias de folga de ${sprint.name}`"
              >
                <div
                  v-if="capacities[sprint.id]?.loading"
                  class="capacity-loading"
                  role="status"
                >
                  <span
                    class="spinner"
                    aria-hidden="true"
                  />Consultando Azure Boards…
                </div>
                <p
                  v-else-if="capacities[sprint.id]?.error"
                  class="capacity-error"
                  role="alert"
                >
                  {{ capacities[sprint.id].error }}
                </p>
                <template v-else-if="capacities[sprint.id]?.data">
                  <div class="capacity-grid">
                    <div class="capacity-stat">
                      <strong>{{ capacities[sprint.id].data.total_capacity_per_day }}</strong><small>unidades de capacidade por dia</small>
                    </div><div class="capacity-stat">
                      <strong>{{ capacities[sprint.id].data.members_with_capacity }}</strong><small>pessoas com capacidade</small>
                    </div><div class="capacity-stat">
                      <strong>{{ capacities[sprint.id].data.total_individual_days_off }}</strong><small>dias de folga individuais no total</small>
                    </div>
                  </div><div class="team-days-off">
                    <strong>Dias de folga do time</strong><ul v-if="capacities[sprint.id].data.team_days_off?.length">
                      <li
                        v-for="day in capacities[sprint.id].data.team_days_off"
                        :key="day.start"
                      >
                        {{ formatDate(day.start) }}<template v-if="day.end !== day.start">
                          até {{ formatDate(day.end) }}
                        </template>
                      </li>
                    </ul><p v-else>
                      Nenhum dia de folga cadastrado para esta Sprint.
                    </p>
                  </div>
                </template>
              </div>
            </div>
          </article>
          <p
            v-if="!sprints.length && !loading && !error"
            class="sprint-timeline-empty"
            role="listitem"
          >
            Nenhuma iteração encontrada.
          </p>
        </div>
      </div>
      <p
        v-if="error"
        class="status error"
        role="alert"
      >
        {{ error }}
      </p><p class="timeline-helper">
        As Sprints estão em ordem cronológica. Role para a esquerda para carregar anteriores; use o botão para carregar todas as próximas.
      </p>
      <div class="load-more">
        <button
          id="load-newer-sprints"
          class="secondary"
          type="button"
          :disabled="loading || !hasNewer"
          @click="load(older, -1)"
        >
          Carregar todas as próximas
        </button>
      </div>
    </div>
  </section>
</template>
