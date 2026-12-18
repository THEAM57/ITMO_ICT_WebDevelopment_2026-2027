<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api, errorMessage } from '../api'

const route = useRoute()
const warrior = ref(null)
const message = ref('')

onMounted(async () => {
  if (!/^\d+$/.test(route.params.id)) {
    message.value = 'Запись не найдена.'
    return
  }
  try {
    const { data } = await api.get(`/practice/warriors/${route.params.id}/`)
    warrior.value = data
  } catch (error) {
    message.value = errorMessage(error)
  }
})
</script>

<template>
  <RouterLink to="/warriors">К списку воинов</RouterLink>
  <p v-if="message" class="error" role="alert">{{ message }}</p>
  <section v-else-if="warrior" class="panel detail">
    <h1>{{ warrior.name }}</h1>
    <dl>
      <dt>Раса</dt><dd>{{ warrior.race_name }}</dd>
      <dt>Уровень</dt><dd>{{ warrior.level }}</dd>
      <dt>Профессия</dt><dd>{{ warrior.profession_details?.title || 'Не выбрана' }}</dd>
    </dl>
  </section>
  <p v-else role="status">Загрузка…</p>
</template>
