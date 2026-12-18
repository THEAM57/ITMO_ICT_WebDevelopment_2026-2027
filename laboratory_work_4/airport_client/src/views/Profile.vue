<script setup>
import { onMounted, ref } from 'vue'
import { api, allOptions, messageFor, session } from '../api'
import EditDialog from '../components/EditDialog.vue'
import EmploymentHistory from '../components/EmploymentHistory.vue'
import { dateLabel } from '../data'

const editor = ref(null)
const employee = ref(null)
const airlines = ref([])
const loading = ref(true)
const problem = ref('')
const saved = ref('')

function email() {
  editor.value = {
    title: 'Изменить почту',
    fields: [{ key: 'email', label: 'Электронная почта', type: 'email', wide: true, required: false, autocomplete: 'email' }],
    initial: session.user,
    async save(values) {
      const { data } = await api.patch('/auth/users/me/', values)
      session.user = data
      saved.value = 'Почта обновлена.'
    },
  }
}

function password() {
  editor.value = {
    title: 'Изменить пароль',
    fields: [
      { key: 'current_password', label: 'Текущий пароль', type: 'password', autocomplete: 'current-password', wide: true },
      { key: 'new_password', label: 'Новый пароль', type: 'password', autocomplete: 'new-password', wide: true },
    ],
    async save(values) {
      await api.post('/auth/users/set_password/', values)
      saved.value = 'Пароль изменён.'
    },
  }
}

onMounted(async () => {
  try {
    const { data } = await api.get('/api/employees/me/')
    employee.value = data
    airlines.value = await allOptions('airlines', (item) => item.name)
  } catch (error) {
    if (error.response?.status !== 404) problem.value = messageFor(error)
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="page-head"><h1>Профиль</h1></div>
  <v-alert v-if="saved" type="success" variant="tonal" class="notice">{{ saved }}</v-alert>
  <section class="panel section padded">
    <h2>Учётная запись</h2>
    <dl class="facts">
      <div><dt>Логин</dt><dd>{{ session.user?.username }}</dd></div>
      <div><dt>Электронная почта</dt><dd>{{ session.user?.email || 'Не указана' }}</dd></div>
      <div><dt>Роль</dt><dd>{{ session.user?.is_staff ? 'Администратор' : 'Пользователь' }}</dd></div>
    </dl>
    <div class="actions"><v-btn variant="outlined" @click="email">Изменить почту</v-btn><v-btn variant="outlined" @click="password">Изменить пароль</v-btn></div>
  </section>
  <section class="panel section">
    <header class="section-head"><h2>Моя кадровая карточка</h2></header>
    <v-progress-linear v-if="loading" indeterminate color="primary" aria-label="Загрузка карточки" />
    <v-alert v-if="problem" type="error" variant="tonal" class="notice">{{ problem }}</v-alert>
    <template v-if="employee">
      <dl class="facts padded">
        <div><dt>ФИО</dt><dd>{{ employee.full_name }}</dd></div>
        <div><dt>Дата рождения</dt><dd>{{ dateLabel(employee.birth_date) }}</dd></div>
        <div><dt>Образование</dt><dd>{{ employee.education }}</dd></div>
        <div><dt>Стаж</dt><dd>{{ employee.experience_years }} лет</dd></div>
        <div><dt>Паспортные данные</dt><dd>{{ employee.passport }}</dd></div>
      </dl>
      <EmploymentHistory :periods="employee.employments" :airlines="airlines" />
    </template>
    <p v-else-if="!loading && !problem" class="empty">К учётной записи кадровая карточка не привязана.</p>
  </section>
  <EditDialog v-if="editor" v-bind="editor" @close="editor = null" />
</template>
