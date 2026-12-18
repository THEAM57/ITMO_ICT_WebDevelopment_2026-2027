<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { mdiAirplane, mdiAccountGroupOutline, mdiBadgeAccountOutline, mdiBookOutline, mdiChartBoxOutline, mdiViewListOutline, mdiAccountCircleOutline, mdiLogout } from '@mdi/js'
import { logOut, messageFor, session } from './api'

const router = useRouter()
const route = useRoute()
const error = ref('')
const leaving = ref(false)
const operations = [
  ['/flights', 'Расписание', mdiAirplane],
  ['/crews', 'Экипажи', mdiAccountGroupOutline],
  ['/employees', 'Сотрудники', mdiBadgeAccountOutline],
]
const reference = [
  ['/catalog', 'Справочники', mdiBookOutline],
  ['/analytics', 'Аналитика', mdiChartBoxOutline],
  ['/fleet', 'Отчёт по флоту', mdiViewListOutline],
]

watch(() => session.token, (value, previous) => {
  if (previous && !value && !route.meta.guest) router.replace('/login')
})

async function leave() {
  leaving.value = true
  error.value = ''
  try {
    await logOut()
  } catch (exception) {
    error.value = messageFor(exception)
  } finally {
    leaving.value = false
  }
}
</script>

<template>
  <v-app>
    <div v-if="session.user" class="workspace">
      <aside class="rail">
        <RouterLink to="/" class="wordmark"><span><v-icon :icon="mdiAirplane" /></span>Аэропорт</RouterLink>
        <nav class="navigation" aria-label="Разделы аэропорта">
          <template v-if="session.user.is_staff">
            <div class="nav-caption">Управление</div>
            <RouterLink v-for="[url, name, icon] in operations" :key="url" :to="url"
              :class="{ active: route.path.startsWith(url) }"><v-icon :icon="icon" size="19" />{{ name }}</RouterLink>
          </template>
          <div class="nav-caption">Данные</div>
          <RouterLink v-for="[url, name, icon] in reference" :key="url" :to="url"
            :class="{ active: route.path.startsWith(url) }"><v-icon :icon="icon" size="19" />{{ name }}</RouterLink>
        </nav>
        <RouterLink to="/profile" class="rail-account">
          <v-icon :icon="mdiAccountCircleOutline" size="23" />
          <span>{{ session.user.username }}<small>{{ session.user.is_staff ? 'Администратор' : 'Пользователь' }}</small></span>
        </RouterLink>
      </aside>

      <div class="workspace-main">
        <header class="topbar">
          <span>Управление аэропортом</span>
          <div class="actions">
            <RouterLink to="/profile">Профиль</RouterLink>
            <v-btn variant="text" size="small" :prepend-icon="mdiLogout" :loading="leaving" @click="leave">Выйти</v-btn>
          </div>
        </header>
        <main class="content" id="main">
          <v-alert v-if="error" type="error" variant="tonal" class="notice">{{ error }}</v-alert>
          <RouterView :key="route.path" />
        </main>
      </div>
    </div>
    <main v-else class="auth-shell"><RouterView :key="route.path" /></main>
  </v-app>
</template>
