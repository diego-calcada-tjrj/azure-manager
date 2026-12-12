<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef, watch } from 'vue';
import SprintCard from '../components/SprintCard.vue';
import { postJson } from '../services/api';
import type { AppConfig, Sprint, SprintWindow } from '../types';

const props = defineProps<{ config: AppConfig; active: boolean }>();
const sprints = ref<Sprint[]>([]);
const status = ref('');
const error = ref('');
const count = ref('');
const loading = ref(false);
const hasOlder = ref(true);
const hasNewer = ref(true);
const expanded = ref(new Set<string>());
const viewport = useTemplateRef<HTMLDivElement>('viewport');
let older = 3;
let newer = 3;
let lastScrollLeft = 0;
let olderGestureActive = false;
let gestureTimer: ReturnType<typeof setTimeout> | undefined;

async function load(nextOlder = older, nextNewer = newer) {
  if (loading.value) return;
  const element = viewport.value;
  const oldCount = sprints.value.length;
  const oldScrollLeft = element?.scrollLeft ?? 0;
  const loadingOlder = sprints.value.length > 0 && nextOlder > older;
  loading.value = true;
  error.value = '';
  status.value = loadingOlder ? 'Carregando Sprints anteriores…' : 'Consultando iterações…';

  try {
    const result = await postJson<SprintWindow>('/api/sprints', {
      ...props.config, older: nextOlder, newer: nextNewer,
    });
    sprints.value = result.sprints;
    older = nextOlder;
    newer = nextNewer;
    hasOlder.value = result.has_older;
    hasNewer.value = result.has_newer;
    count.value = `${result.sprints.length} de ${result.total} sprints`;
    status.value = 'Iterações carregadas.';
    const current = result.sprints.find(sprint => sprint.position === 'current');
    expanded.value = new Set(current ? [current.id] : []);
    await nextTick();

    if (loadingOlder && element) {
      const added = Math.max(0, result.sprints.length - oldCount);
      const width = element.querySelector<HTMLElement>('.sprint-card')?.getBoundingClientRect().width ?? 250;
      element.scrollLeft = oldScrollLeft + added * width;
    } else if (!oldCount && current && element) {
      const card = element.querySelector<HTMLElement>('.sprint-card.current');
      if (card) element.scrollLeft = Math.max(0, card.offsetLeft - element.clientWidth * 0.44);
    }
    lastScrollLeft = element?.scrollLeft ?? 0;
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : 'Falha ao carregar iterações.';
    status.value = error.value;
  } finally {
    loading.value = false;
  }
}

function toggleCapacity(id: string) {
  const next = new Set(expanded.value);
  if (next.has(id)) next.delete(id);
  else next.add(id);
  expanded.value = next;
}

function beginOlderLoad() {
  if (!olderGestureActive && hasOlder.value && !loading.value) {
    olderGestureActive = true;
    void load(older + 3, newer);
  }
  clearTimeout(gestureTimer);
  gestureTimer = setTimeout(() => { olderGestureActive = false; }, 650);
}

function onScroll() {
  const left = viewport.value?.scrollLeft ?? 0;
  const movingLeft = left < lastScrollLeft;
  lastScrollLeft = left;
  if (movingLeft && left <= 24) beginOlderLoad();
}

function onWheel(event: WheelEvent) {
  const delta = event.deltaX || (event.shiftKey ? event.deltaY : 0);
  if (delta < 0 && (viewport.value?.scrollLeft ?? 0) <= 24) beginOlderLoad();
}

watch(() => props.config, () => { if (props.active) void load(3, 3); }, { deep: true });
watch(() => props.active, active => { if (active && !sprints.value.length) void load(); });
onMounted(() => { if (props.active) void load(); });
onBeforeUnmount(() => clearTimeout(gestureTimer));
</script>

<template>
  <section id="page-sprints" class="page">
    <div class="page-heading">
      <h1>Sprints do time</h1>
      <p>Consulte o calendário de iterações da equipe no Azure Boards.</p>
    </div>
    <div class="card">
      <div class="heading-actions" style="margin:0 0 14px">
        <button id="refresh-sprints" class="secondary" type="button" :disabled="loading" @click="load(3, 3)">
          Atualizar iterações
        </button>
        <span id="sprints-status" class="status" role="status" aria-live="polite">{{ status }}</span>
        <span id="sprints-count" class="status sprint-count">{{ count }}</span>
      </div>
      <div v-if="loading" id="sprints-loading" class="loading" role="status">
        <span class="spinner" aria-hidden="true" />Carregando iterações do Azure Boards…
      </div>
      <div
        id="sprints-table"
        ref="viewport"
        class="timeline-scroll"
        role="region"
        aria-label="Linha do tempo de Sprints; use as setas esquerda e direita para navegar"
        tabindex="0"
        :aria-busy="loading"
        @scroll.passive="onScroll"
        @wheel.passive="onWheel"
      >
        <div id="sprints-timeline" class="sprint-timeline" role="list" aria-label="Sprints em ordem cronológica">
          <SprintCard
            v-for="sprint in sprints"
            :key="sprint.id"
            :sprint="sprint"
            :config="config"
            :expanded="expanded.has(sprint.id)"
            @toggle="toggleCapacity"
          />
          <p v-if="!sprints.length && !loading && !error" class="sprint-timeline-empty" role="listitem">
            Nenhuma iteração encontrada.
          </p>
        </div>
      </div>
      <p v-if="error" class="status error" role="alert">{{ error }}</p>
      <p class="timeline-helper">As Sprints estão em ordem cronológica. Role para a esquerda para carregar anteriores; use o botão para carregar todas as próximas.</p>
      <div class="load-more">
        <button id="load-newer-sprints" class="secondary" type="button" :disabled="loading || !hasNewer" @click="load(older, -1)">
          Carregar todas as próximas
        </button>
      </div>
    </div>
  </section>
</template>
