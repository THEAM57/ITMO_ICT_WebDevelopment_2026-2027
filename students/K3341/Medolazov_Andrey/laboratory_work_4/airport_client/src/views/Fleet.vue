<script setup>
import { onMounted, ref } from 'vue'
import { api, messageFor } from '../api'
import StatusChip from '../components/StatusChip.vue'

const fleet = ref(null)
const error = ref('')
onMounted(async () => {
  try {
    const { data } = await api.get('/api/reports/fleet/')
    fleet.value = data
  } catch (exception) {
    error.value = exception.response?.status === 404 ? 'Компания-владелец аэропорта ещё не назначена.' : messageFor(exception)
  }
})
</script>

<template>
  <div class="page-head"><div><h1>Отчёт по флоту</h1><p v-if="fleet">{{ fleet.airline.name }} · Всего бортов: {{ fleet.total_aircraft }}</p></div></div>
  <v-alert v-if="error" type="error" variant="tonal" class="notice">{{ error }}</v-alert>
  <v-progress-linear v-else-if="!fleet" indeterminate color="primary" aria-label="Загрузка отчёта" />
  <template v-if="fleet">
    <p v-if="!fleet.types.length" class="panel empty">У компании пока нет бортов.</p>
    <section v-for="type in fleet.types" :key="type.id" class="panel section">
      <header class="section-head"><div><h2>{{ type.name }}</h2><p>{{ type.manufacturer }} · {{ type.speed }} км/ч · Бортов: {{ type.aircraft_count }}</p></div></header>
      <v-table class="data-table">
        <thead><tr><th>Бортовой номер</th><th>Места</th><th>Состояние</th></tr></thead>
        <tbody><tr v-for="plane in type.aircraft" :key="plane.id">
          <td class="row-title">{{ plane.registration }}</td><td>{{ plane.seats }}</td><td><StatusChip :value="plane.status" /></td>
        </tr></tbody>
      </v-table>
    </section>
  </template>
</template>
