<script setup>
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { mdiAirplane } from '@mdi/js'
import { api, logIn, messageFor, session } from '../api'
import Fields from '../components/Fields.vue'

const route = useRoute()
const router = useRouter()
const register = computed(() => route.name === 'register')
const values = reactive({ username: '', email: '', password: '', re_password: '' })
const pending = ref(false)
const error = ref('')
const fields = computed(() => [
  { key: 'username', label: 'Логин', wide: true, autocomplete: 'username' },
  ...(register.value ? [{ key: 'email', label: 'Электронная почта', type: 'email', wide: true, autocomplete: 'email', required: false }] : []),
  { key: 'password', label: 'Пароль', type: 'password', wide: true, autocomplete: register.value ? 'new-password' : 'current-password' },
  ...(register.value ? [{ key: 're_password', label: 'Повторите пароль', type: 'password', wide: true, autocomplete: 'new-password' }] : []),
])

async function submit() {
  if (pending.value) return
  pending.value = true
  error.value = ''
  const credentials = { username: values.username.trim(), password: values.password }
  try {
    if (register.value) {
      await api.post('/auth/users/', { ...credentials, email: values.email.trim(), re_password: values.re_password })
      await router.push({ name: 'login', query: { registered: '1' } })
    } else {
      await logIn(credentials)
      const next = route.query.next
      await router.replace(typeof next === 'string' && next.startsWith('/') && !next.startsWith('//')
        ? next : (session.user.is_staff ? '/flights' : '/analytics'))
    }
  } catch (exception) {
    error.value = messageFor(exception, fields.value)
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <section class="auth-card">
    <RouterLink to="/" class="wordmark auth-brand"><span><v-icon :icon="mdiAirplane" /></span>Аэропорт</RouterLink>
    <h1>{{ register ? 'Создать аккаунт' : 'Вход в систему' }}</h1>
    <v-alert v-if="route.query.registered === '1'" type="success" variant="tonal" class="notice">Аккаунт создан. Войдите со своим логином.</v-alert>
    <form @submit.prevent="submit">
      <Fields :fields="fields" :values="values" />
      <v-alert v-if="error" type="error" variant="tonal" class="notice">{{ error }}</v-alert>
      <v-btn color="primary" type="submit" block :loading="pending">{{ register ? 'Зарегистрироваться' : 'Войти' }}</v-btn>
    </form>
    <RouterLink class="auth-link" :to="register ? '/login' : '/register'">{{ register ? 'Уже есть аккаунт? Войти' : 'Зарегистрироваться' }}</RouterLink>
  </section>
</template>
