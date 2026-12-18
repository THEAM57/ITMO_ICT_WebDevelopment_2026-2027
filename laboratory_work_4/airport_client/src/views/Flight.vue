<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api, allOptions, messageFor, resourcePath } from '../api'
import { airportName, dateTime, ROLES, routeName, toApiTime, toFormTime, useItem } from '../data'
import { flightChoices, flightFields, flightInitial, flightPayload } from '../flightFields'
import StatusChip from '../components/StatusChip.vue'
import EditDialog from '../components/EditDialog.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'

const id = useRoute().params.id
const { item: flight, problem, reload } = useItem('flights', id)
const edit = ref(null)
const confirmation = ref(null)
const actionError = ref('')
const loadingChoices = ref(false)
const planned = computed(() => flight.value?.status === 'planned')
const members = computed(() => {
  if (!flight.value) return []
  const clearances = new Map(flight.value.clearances.map((entry) => [entry.employee, entry]))
  return flight.value.crew_details.memberships.map((member) => ({
    ...member,
    clearance: clearances.get(member.employee),
  }))
})
const blockers = computed(() => {
  if (!planned.value) return []
  const labels = []
  if (flight.value.aircraft_details.status !== 'ready') labels.push('Борт находится в ремонте.')
  const present = new Set(members.value.map((member) => member.role))
  const missing = Object.entries(ROLES).filter(([role]) => !present.has(role)).map(([, label]) => label.toLowerCase())
  if (missing.length) labels.push('Не заполнены роли: ' + missing.join(', ') + '.')
  const day = toFormTime(flight.value.departure).slice(0, 10)
  const inactive = members.value.filter((member) => !member.employee_details.employments.some(
    (period) => period.hired_at <= day && (!period.dismissed_at || day < period.dismissed_at),
  ))
  if (inactive.length) labels.push('Не работают на дату рейса: ' + inactive.map((member) => member.employee_details.full_name).join(', ') + '.')
  const unchecked = members.value.filter((member) => !member.clearance?.approved).length
  if (unchecked) labels.push('Без подтверждённого допуска: ' + unchecked + '.')
  return labels
})

async function editFlight() {
  loadingChoices.value = true
  actionError.value = ''
  try {
    edit.value = {
      title: 'Редактировать рейс',
      fields: flightFields(await flightChoices()),
      initial: flightInitial(flight.value),
      save: (payload) => api.patch(resourcePath('flights', id), flightPayload(payload)),
    }
  } catch (error) {
    actionError.value = messageFor(error)
  } finally {
    loadingChoices.value = false
  }
}

async function editStop(stop = null) {
  loadingChoices.value = true
  actionError.value = ''
  try {
    const airports = await allOptions('airports', airportName)
    const { origin, destination } = flight.value.route_details
    const position = Math.max(0, ...flight.value.stops.map((entry) => entry.position)) + 1
    edit.value = {
      title: stop ? 'Редактировать посадку' : 'Добавить посадку',
      fields: [
        { key: 'airport', label: 'Аэропорт', options: airports.filter((entry) => ![origin, destination].includes(entry.value)) },
        { key: 'position', label: 'Порядок посадки', type: 'number', min: 1, default: position },
        { key: 'arrival', label: 'Прилёт, МСК', type: 'datetime-local', step: 1 },
        { key: 'departure', label: 'Вылет, МСК', type: 'datetime-local', step: 1 },
      ],
      initial: stop ? flightInitial(stop) : {},
      save: (values) => api[stop ? 'patch' : 'post'](resourcePath('transit-stops', stop?.id), { ...flightPayload(values), flight: flight.value.id }),
    }
  } catch (error) {
    actionError.value = messageFor(error)
  } finally {
    loadingChoices.value = false
  }
}

function editClearance(member) {
  const record = member.clearance
  edit.value = {
    title: 'Допуск · ' + member.employee_details.full_name,
    fields: [
      { key: 'approved', label: 'Допущен к рейсу', type: 'checkbox', wide: true },
      { key: 'note', label: 'Примечание', maxlength: 300, required: false, wide: true },
    ],
    initial: record || {},
    save: (values) => api[record ? 'patch' : 'post'](resourcePath('clearances', record?.id), {
      ...values, flight: flight.value.id, employee: member.employee, checked_at: new Date().toISOString(),
    }),
  }
}

function changeStatus(action, title, label, color) {
  confirmation.value = { title, label, color, text: flight.value.number + ' · ' + routeName(flight.value.route_details),
    action: () => api.post(resourcePath('flights', id) + action + '/'),
  }
}

function removeRelated(resource, record, title) {
  confirmation.value = { title, label: 'Удалить', color: 'error', action: () => api.delete(resourcePath(resource, record.id)) }
}

onMounted(reload)
</script>

<template>
  <RouterLink class="back" to="/flights">← Расписание</RouterLink>
  <v-alert v-if="problem" type="error" variant="tonal" class="notice">{{ problem }}</v-alert>
  <v-progress-linear v-else-if="!flight" indeterminate color="primary" aria-label="Загрузка рейса" />
  <template v-if="flight">
    <div class="page-head">
      <div><div class="title-line"><h1>Рейс {{ flight.number }}</h1><StatusChip :value="flight.status" /></div>
        <p>{{ flight.route_details.origin_details.city }} → {{ flight.route_details.destination_details.city }}</p></div>
      <div class="actions">
        <v-btn v-if="planned" variant="outlined" :loading="loadingChoices" @click="editFlight">Редактировать</v-btn>
        <v-btn v-if="planned" color="primary" @click="changeStatus('dispatch', 'Подтвердить вылет?', 'Зафиксировать вылет', 'primary')">Зафиксировать вылет</v-btn>
        <v-btn v-if="planned" color="error" variant="text" @click="changeStatus('cancel', 'Отменить рейс?', 'Отменить рейс', 'error')">Отменить рейс</v-btn>
        <v-btn v-if="flight.status === 'departed'" color="primary" @click="changeStatus('complete', 'Завершить рейс?', 'Завершить рейс', 'primary')">Завершить рейс</v-btn>
      </div>
    </div>
    <v-alert v-if="actionError" type="error" variant="tonal" class="notice">{{ actionError }}</v-alert>
    <div class="summary-grid">
      <div class="panel stat"><span>Вылет · {{ flight.route_details.origin_details.code }}</span><strong>{{ dateTime(flight.departure) }}</strong></div>
      <div class="panel stat"><span>Прилёт · {{ flight.route_details.destination_details.code }}</span><strong>{{ dateTime(flight.arrival) }}</strong></div>
      <div class="panel stat"><span>Свободные места</span><strong>{{ flight.free_seats }} из {{ flight.aircraft_details.seats }}</strong>
        <small>{{ flight.status === 'planned' && flight.free_seats > 0 ? 'Есть места на рейс' : 'Места недоступны для продажи' }}</small></div>
      <div class="panel stat"><span>Борт</span><strong>{{ flight.aircraft_details.registration }}</strong><small>{{ flight.aircraft_details.type_details.name }}</small></div>
    </div>

    <v-alert v-if="planned && blockers.length" type="warning" variant="tonal" class="notice" title="Что проверить перед вылетом">
      <ul class="notice-list"><li v-for="blocker in blockers" :key="blocker">{{ blocker }}</li></ul>
    </v-alert>

    <section class="panel section">
      <header class="section-head"><div><h2>Экипаж и допуски</h2><RouterLink :to="'/crews/' + flight.crew">{{ flight.crew_details.name }}</RouterLink></div></header>
      <v-table class="data-table">
        <thead><tr><th>Сотрудник</th><th>Роль</th><th>Допуск</th><th v-if="planned">Действия</th></tr></thead>
        <tbody>
          <tr v-for="member in members" :key="member.id">
            <td><RouterLink :to="'/employees/' + member.employee">{{ member.employee_details.full_name }}</RouterLink></td>
            <td>{{ ROLES[member.role] }}</td>
            <td>{{ member.clearance ? (member.clearance.approved ? 'Допущен' : 'Не допущен') : 'Не проверен' }}
              <small v-if="member.clearance?.note">{{ member.clearance.note }}</small></td>
            <td v-if="planned"><div class="actions">
              <v-btn size="small" variant="text" color="primary" @click="editClearance(member)">{{ member.clearance ? 'Изменить допуск' : 'Оформить допуск' }}</v-btn>
              <v-btn v-if="member.clearance" size="small" variant="text" color="error" @click="removeRelated('clearances', member.clearance, 'Удалить допуск?')">Удалить</v-btn>
            </div></td>
          </tr>
          <tr v-if="!members.length"><td :colspan="planned ? 4 : 3" class="empty">Экипаж пока без участников.</td></tr>
        </tbody>
      </v-table>
    </section>

    <section class="panel section">
      <header class="section-head"><h2>Транзитные посадки</h2>
        <v-btn v-if="planned" variant="tonal" color="primary" :disabled="loadingChoices" @click="editStop()">Добавить посадку</v-btn></header>
      <v-table v-if="flight.stops.length" class="data-table">
        <thead><tr><th>Порядок</th><th>Аэропорт</th><th>Прилёт, МСК</th><th>Вылет, МСК</th><th v-if="planned">Действия</th></tr></thead>
        <tbody><tr v-for="stop in flight.stops" :key="stop.id">
          <td>{{ stop.position }}</td><td>{{ airportName(stop.airport_details) }}</td>
          <td>{{ dateTime(stop.arrival) }}</td><td>{{ dateTime(stop.departure) }}</td>
          <td v-if="planned"><div class="actions">
            <v-btn size="small" variant="text" color="primary" :disabled="loadingChoices" @click="editStop(stop)">Изменить</v-btn>
            <v-btn size="small" variant="text" color="error" @click="removeRelated('transit-stops', stop, 'Удалить посадку?')">Удалить</v-btn>
          </div></td>
        </tr></tbody>
      </v-table>
      <p v-else class="empty">У рейса нет транзитных посадок.</p>
    </section>
  </template>
  <EditDialog v-if="edit" v-bind="edit" @close="edit = null" @saved="reload" />
  <ConfirmDialog v-if="confirmation" v-bind="confirmation" @close="confirmation = null" @done="reload" />
</template>
