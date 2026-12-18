<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api, allOptions, messageFor } from '../api'
import { routeName } from '../data'

const routes = ref([])
const airlines = ref([])
const route = ref('')
const airline = ref('')
const threshold = ref(50)
const lookupError = ref('')
const requests = reactive(Object.fromEntries(['popular-type', 'low-occupancy', 'maintenance', 'employees']
  .map((key) => [key, { pending: false, error: '', result: null }])))

async function run(key, params) {
  const request = requests[key]
  request.pending = true
  request.error = ''
  request.result = null
  try {
    const { data } = await api.get('/api/analytics/' + key + '/', { params })
    request.result = data
  } catch (error) {
    request.error = messageFor(error)
  } finally {
    request.pending = false
  }
}

async function choices() {
  try {
    routes.value = await allOptions('routes', routeName)
    airlines.value = await allOptions('airlines', (item) => item.name)
    lookupError.value = ''
  } catch (error) {
    lookupError.value = messageFor(error)
  }
}

onMounted(() => { choices(); run('maintenance'); run('employees') })
</script>

<template>
  <div class="page-head"><h1>Аналитика</h1></div>
  <v-alert v-if="lookupError" type="error" variant="tonal" class="notice">{{ lookupError }}
    <v-btn variant="text" @click="choices">Повторить</v-btn></v-alert>
  <div class="analytics-grid">
    <section class="panel padded">
      <h2>Самая частая марка на маршруте</h2>
      <form class="query-form" @submit.prevent="run('popular-type', { route_id: route })">
        <label class="field"><span>Маршрут</span><select v-model="route" required><option value="">Выберите маршрут</option>
          <option v-for="item in routes" :key="item.value" :value="item.value">{{ item.label }}</option></select></label>
        <v-btn color="primary" variant="tonal" type="submit" :loading="requests['popular-type'].pending">Показать</v-btn>
      </form>
      <v-alert v-if="requests['popular-type'].error" type="error" variant="tonal" class="notice">{{ requests['popular-type'].error }}</v-alert>
      <template v-if="requests['popular-type'].result">
        <ul v-if="requests['popular-type'].result.results.length" class="result-list">
          <li v-for="item in requests['popular-type'].result.results" :key="item.aircraft__aircraft_type_id">
            <strong>{{ item.aircraft__aircraft_type__name }}</strong><span>Рейсов: {{ item.flights_count }}</span></li>
        </ul>
        <p v-else class="muted">По этому маршруту нет рейсов для расчёта.</p>
      </template>
    </section>
    <section class="panel padded">
      <h2>Маршруты с низкой заполняемостью</h2>
      <form class="query-form" @submit.prevent="run('low-occupancy', { threshold })">
        <label class="field"><span>Заполнено менее, %</span><input type="number" v-model="threshold" min="0" max="100" step="any" required></label>
        <v-btn color="primary" variant="tonal" type="submit" :loading="requests['low-occupancy'].pending">Показать</v-btn>
      </form>
      <v-alert v-if="requests['low-occupancy'].error" type="error" variant="tonal" class="notice">{{ requests['low-occupancy'].error }}</v-alert>
      <template v-if="requests['low-occupancy'].result">
        <ul v-if="requests['low-occupancy'].result.results.length" class="result-list">
          <li v-for="item in requests['low-occupancy'].result.results" :key="item.id">
            <strong>{{ routeName(item) }}</strong><span>{{ item.origin_details.city }} → {{ item.destination_details.city }}</span></li>
        </ul>
        <p v-else class="muted">При пороге {{ requests['low-occupancy'].result.threshold }}% подходящих маршрутов нет.</p>
      </template>
    </section>
    <section class="panel padded">
      <h2>Борта в ремонте</h2>
      <form class="query-form" @submit.prevent="run('maintenance', airline ? { airline_id: airline } : {})">
        <label class="field"><span>Авиакомпания</span><select v-model="airline"><option value="">Все компании</option>
          <option v-for="item in airlines" :key="item.value" :value="item.value">{{ item.label }}</option></select></label>
        <v-btn color="primary" variant="tonal" type="submit" :loading="requests.maintenance.pending">Посчитать</v-btn>
      </form>
      <v-alert v-if="requests.maintenance.error" type="error" variant="tonal" class="notice">{{ requests.maintenance.error }}</v-alert>
      <p v-if="requests.maintenance.result" class="number-result">{{ requests.maintenance.result.count }} <span>в ремонте</span></p>
    </section>
    <section class="panel padded">
      <div class="section-inline"><h2>Сотрудники авиакомпаний</h2>
        <v-btn variant="text" size="small" color="primary" :loading="requests.employees.pending" @click="run('employees')">Обновить</v-btn></div>
      <v-alert v-if="requests.employees.error" type="error" variant="tonal" class="notice">{{ requests.employees.error }}</v-alert>
      <ul v-if="requests.employees.result?.length" class="result-list">
        <li v-for="item in requests.employees.result" :key="item.id"><strong>{{ item.name }}</strong><span>{{ item.employees_count }}</span></li>
      </ul>
      <p v-else-if="requests.employees.result" class="muted">Авиакомпании не найдены.</p>
    </section>
  </div>
</template>
