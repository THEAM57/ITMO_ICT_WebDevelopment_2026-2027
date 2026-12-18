<script setup>
import { dateLabel } from '../data'
defineProps({ periods: Array, airlines: Array })
</script>

<template>
  <p v-if="!periods.length" class="empty">Трудовых периодов пока нет.</p>
  <v-table v-else class="data-table">
    <thead><tr><th>Авиакомпания</th><th>Приём</th><th>Увольнение</th></tr></thead>
    <tbody>
      <tr v-for="period in [...periods].sort((a, b) => b.hired_at.localeCompare(a.hired_at))" :key="period.id">
        <td>{{ airlines.find((airline) => airline.value === period.airline)?.label || 'ID ' + period.airline }}</td>
        <td>{{ dateLabel(period.hired_at) }}</td><td>{{ period.dismissed_at ? dateLabel(period.dismissed_at) : 'Открытый период' }}</td>
      </tr>
    </tbody>
  </v-table>
</template>
