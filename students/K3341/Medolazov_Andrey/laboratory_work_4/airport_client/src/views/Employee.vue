<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api, allOptions, resourcePath, messageFor } from '../api'
import { useItem, dateLabel, today } from '../data'
import { employeeFields } from '../peopleFields'
import EditDialog from '../components/EditDialog.vue'
import EmploymentHistory from '../components/EmploymentHistory.vue'

const id = useRoute().params.id
const { item: employee, problem, reload } = useItem('employees', id)
const airlines = ref([])
const lookupError = ref('')
const loading = ref(true)
const edit = ref(null)
const open = computed(() => employee.value?.employments.some((period) => !period.dismissed_at))

async function loadAirlines() {
  loading.value = true
  try {
    airlines.value = await allOptions('airlines', (item) => item.name)
    lookupError.value = ''
  } catch (error) {
    lookupError.value = messageFor(error)
  } finally {
    loading.value = false
  }
}

function editEmployee() {
  edit.value = { title: 'Кадровая карточка', fields: employeeFields, initial: employee.value,
    save: (values) => api.patch(resourcePath('employees', id), values) }
}

function hire() {
  edit.value = {
    title: 'Принять на работу',
    fields: [
      { key: 'airline', label: 'Авиакомпания', options: airlines.value, wide: true },
      { key: 'hired_at', label: 'Дата приёма', type: 'date', default: today() },
    ],
    save: (values) => api.post(resourcePath('employments'), { ...values, employee: Number(id) }),
  }
}

function dismiss() {
  edit.value = {
    title: 'Уволить сотрудника',
    fields: [{ key: 'dismissed_at', label: 'Дата увольнения', type: 'date', default: today() }],
    save: (values) => api.post(resourcePath('employees', id) + 'dismiss/', values),
  }
}

onMounted(() => { reload(); loadAirlines() })
</script>

<template>
  <RouterLink class="back" to="/employees">← Сотрудники</RouterLink>
  <v-alert v-if="problem" type="error" variant="tonal" class="notice">{{ problem }}</v-alert>
  <v-progress-linear v-else-if="!employee" indeterminate color="primary" aria-label="Загрузка сотрудника" />
  <template v-if="employee">
    <div class="page-head"><h1>{{ employee.full_name }}</h1><v-btn variant="outlined" @click="editEmployee">Редактировать</v-btn></div>
    <div class="panel section padded">
      <h2>Кадровая карточка</h2>
      <dl class="facts">
        <div><dt>Дата рождения</dt><dd>{{ dateLabel(employee.birth_date) }}</dd></div>
        <div><dt>Возраст</dt><dd>{{ employee.age }}</dd></div>
        <div><dt>Образование</dt><dd>{{ employee.education }}</dd></div>
        <div><dt>Стаж</dt><dd>{{ employee.experience_years }} лет</dd></div>
        <div><dt>Паспортные данные</dt><dd>{{ employee.passport }}</dd></div>
        <div><dt>Учётная запись</dt><dd>{{ employee.username || 'Не привязана' }}</dd></div>
      </dl>
    </div>
    <section class="panel section">
      <header class="section-head"><h2>История трудоустройства</h2>
        <v-btn v-if="open" variant="tonal" color="error" @click="dismiss">Уволить</v-btn>
        <v-btn v-else color="primary" :disabled="loading || !!lookupError" @click="hire">Принять на работу</v-btn></header>
      <v-alert v-if="lookupError" type="error" variant="tonal" class="notice">{{ lookupError }}
        <v-btn variant="text" @click="loadAirlines">Повторить</v-btn></v-alert>
      <EmploymentHistory :periods="employee.employments" :airlines="airlines" />
    </section>
  </template>
  <EditDialog v-if="edit" v-bind="edit" @saved="reload" @close="edit = null" />
</template>
