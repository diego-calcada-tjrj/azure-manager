<script setup lang="ts">
import CommandConsole from './components/CommandConsole.vue';
import ConnectionBar from './components/ConnectionBar.vue';
import DuplicateSprintPage from './pages/DuplicateSprintPage.vue';
import SettingsPage from './pages/SettingsPage.vue';
import TeamSprintsPage from './pages/TeamSprintsPage.vue';
import { useApplication } from './composables/useApplication';

const navigation = [
  { id: 'sprints', label: 'Sprints do time' },
  { id: 'duplicate', label: 'Duplicar Sprint' },
  { id: 'settings', label: 'Configurações' },
] as const;

const {
  page, config, ready, connection, connectionTitle, connectionAction,
  actionDisabled, authOutput, showSensitive, handleConnectionAction,
  startLogin, settingsSaved,
} = useApplication();
</script>

<template>
  <div class="layout">
    <aside class="sidebar">
      <div class="brand">Azure Sprint Planner<small>Azure DevOps Boards</small></div>
      <nav aria-label="Menu principal">
        <button
          v-for="item in navigation"
          :key="item.id"
          type="button"
          class="nav-item"
          :data-page="item.id"
          :class="{ active: page === item.id }"
          :aria-current="page === item.id ? 'page' : undefined"
          @click="page = item.id"
        >{{ item.label }}</button>
      </nav>
    </aside>

    <main>
      <ConnectionBar
        :state="connection.state"
        :title="connectionTitle"
        :detail="connection.detail"
        :user-name="connection.user_name || ''"
        :action="connectionAction"
        :disabled="actionDisabled"
        @action="handleConnectionAction"
      />
      <div v-if="!ready" class="card loading" role="status">
        <span class="spinner" aria-hidden="true" />Carregando configurações locais…
      </div>
      <template v-else>
        <TeamSprintsPage v-show="page === 'sprints'" :config="config" :active="page === 'sprints'" />
        <DuplicateSprintPage v-show="page === 'duplicate'" :config="config" :active="page === 'duplicate'" />
        <SettingsPage
          v-show="page === 'settings'"
          :config="config"
          :auth-output="authOutput"
          @saved="settingsSaved"
          @login="startLogin"
          @sensitive-change="showSensitive = $event"
        />
      </template>
    </main>
  </div>
  <CommandConsole :show-sensitive="showSensitive" />
</template>
