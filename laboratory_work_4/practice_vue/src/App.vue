<script setup>
import { ref } from 'vue'
import { api, errorMessage, setToken, token } from './api'

const username = ref('')
const password = ref('')
const pending = ref(false)
const message = ref('')

async function login() {
  pending.value = true
  message.value = ''
  try {
    const { data } = await api.post('/auth/token/login/', {
      username: username.value.trim(),
      password: password.value,
    })
    setToken(data.auth_token)
    password.value = ''
  } catch (error) {
    message.value = errorMessage(error)
  } finally {
    pending.value = false
  }
}

async function logout() {
  pending.value = true
  message.value = ''
  try {
    await api.post('/auth/token/logout/')
    setToken('')
  } catch (error) {
    message.value = errorMessage(error)
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <header class="topbar">
    <div class="topbar-inner">
      <nav aria-label="Разделы практической">
        <RouterLink to="/hi">Начало</RouterLink>
        <RouterLink to="/warriors">Воины</RouterLink>
      </nav>
      <button v-if="token" class="secondary" :disabled="pending" @click="logout">Выйти</button>
    </div>
  </header>
  <main>
    <p v-if="message" class="error" role="alert">{{ message }}</p>
    <RouterView v-if="token || $route.path === '/hi'" :key="$route.path" />
    <form v-else class="panel login" @submit.prevent="login">
      <h1>Вход в практическую</h1>
      <label>Логин <input v-model="username" autocomplete="username" required></label>
      <label>Пароль <input v-model="password" type="password" autocomplete="current-password" required></label>
      <button :disabled="pending">Войти</button>
    </form>
  </main>
</template>
