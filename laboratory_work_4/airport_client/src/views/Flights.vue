<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { mdiPlus } from '@mdi/js'
import { api, resourcePath, messageFor } from '../api'
import { STATUS, optionsOf, usePage, departureDay, departureTime, routeName } from '../data'
import { flightChoices, flightFields, flightPayload } from '../flightFields'
import EditDialog from '../components/EditDialog.vue'
import Pager from '../components/Pager.vue'
import StatusChip from '../components/StatusChip.vue'

const router = useRouter()
const { data, page, pending, problem, load } = usePage('flights')
const filters = reactive({ search: '', status: '', route_id: '', ordering: 'departure' })
const applied = ref({ ...filters })
const choices = ref(null)
const lookupError = ref('')
const editor = ref(false)

async function loadChoices() {
  try {
    choices.value = await flightChoices()
    lookupError.value = ''
  } catch (error) {
    lookupError.value = messageFor(error)
  }
}

function applyFilters() {
  applied.value = { ...filters, search: filters.search.trim() }
  load(applied.value, 1)
}

async function createFlight(values) {
  const { data: created } = await api.post(resourcePath('flights'), flightPayload(values))
  return created
}

onMounted(() => {
  load(applied.value, 1)
  loadChoices()
})
</script>

<template>
  <div class="page-head">
    <div><h1>Расписание рейсов</h1><p>Вылет и прилёт указаны по московскому времени.</p></div>
    <v-btn color="primary" :prepend-icon="mdiPlus" :disabled="!choices" @click="editor = true">Новый рейс</v-btn>
  </div>
  <v-alert v-if="lookupError" type="error" variant="tonal" class="notice">
    {{ lookupError }} <v-btn variant="text" size="small" @click="loadChoices">Повторить</v-btn>
  </v-alert>
  <section class="panel">
    <form class="toolbar" @submit.prevent="applyFilters">
      <label class="field grow"><span>Поиск рейса</span><input v-model="filters.search" placeholder="Номер или код аэропорта"></label>
      <label class="field"><span>Статус</span>
        <select v-model="filters.status">
          <option value="">Все статусы</option>
          <option v-for="status in optionsOf(STATUS)" :key="status.value" :value="status.value">{{ status.label }}</option>
        </select>
      </label>
      <label class="field"><span>Маршрут</span>
        <select v-model="filters.route_id">
          <option value="">Все маршруты</option>
          <option v-for="route in choices?.routes || []" :key="route.value" :value="route.value">{{ route.label }}</option>
        </select>
      </label>
      <label class="field"><span>Порядок вылета</span>
        <select v-model="filters.ordering"><option value="departure">По возрастанию</option><option value="-departure">По убыванию</option></select>
      </label>
      <v-btn type="submit" variant="tonal" color="primary" :disabled="pending">Применить</v-btn>
    </form>
    <v-progress-linear v-if="pending" color="primary" indeterminate aria-label="Загрузка рейсов" />
    <v-alert v-if="problem" type="error" variant="tonal" class="notice">{{ problem }}</v-alert>
    <v-table v-else class="data-table">
      <thead><tr><th>Рейс</th><th>Маршрут</th><th>Время вылета</th><th>Борт</th><th>Заполненность</th><th>Статус</th></tr></thead>
      <tbody>
        <tr v-for="flight in data.results" :key="flight.id">
          <td class="nowrap"><RouterLink class="row-title" :to="'/flights/' + flight.id">{{ flight.number }}</RouterLink></td>
          <td><strong class="nowrap">{{ routeName(flight.route_details) }}</strong>
            <small>{{ flight.route_details.origin_details.city }} → {{ flight.route_details.destination_details.city }}</small></td>
          <td class="nowrap"><strong>{{ departureTime(flight.departure) }}</strong><small>{{ departureDay(flight.departure) }}</small></td>
          <td class="nowrap">{{ flight.aircraft_details.registration }}<small>{{ flight.aircraft_details.type_details.name }}</small></td>
          <td class="occupancy"><strong>{{ flight.occupancy_percent }}%</strong>
            <span class="bar" aria-hidden="true"><span :style="{ width: flight.occupancy_percent + '%' }" /></span></td>
          <td><StatusChip :value="flight.status" /></td>
        </tr>
        <tr v-if="!data.results.length && !pending"><td colspan="6" class="empty">По выбранным условиям рейсов нет.</td></tr>
      </tbody>
    </v-table>
    <Pager v-if="!problem" :data="data" :page="page" :busy="pending" @page="load(applied, $event)" />
  </section>
  <EditDialog v-if="editor" title="Новый рейс" :fields="flightFields(choices)" :save="createFlight"
    @close="editor = false" @saved="router.push('/flights/' + $event.id)" />
</template>
