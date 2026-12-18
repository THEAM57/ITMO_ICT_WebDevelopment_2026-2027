<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import WarriorForm from '../components/WarriorForm.vue'
import WarriorList from '../components/WarriorList.vue'
import { api, errorMessage } from '../api'

const router = useRouter()
const warriors = ref([])
const page = ref(1)
const previous = ref(false)
const next = ref(false)
const pending = ref(true)
const message = ref('')

async function fetchWarriors(targetPage = page.value) {
  pending.value = true
  message.value = ''
  try {
    const { data } = await api.get('/practice/warriors/', { params: { page: targetPage } })
    warriors.value = data.results
    page.value = targetPage
    previous.value = Boolean(data.previous)
    next.value = Boolean(data.next)
  } catch (error) {
    message.value = errorMessage(error)
  } finally {
    pending.value = false
  }
}

onMounted(() => fetchWarriors())
</script>

<template>
  <h1>Воины</h1>
  <div class="columns">
    <section class="panel" aria-labelledby="list-heading">
      <div class="section-header">
        <h2 id="list-heading">Список воинов</h2>
        <button type="button" class="secondary" :disabled="pending" @click="fetchWarriors()">Обновить</button>
      </div>
      <p v-if="pending" role="status">Загрузка…</p>
      <p v-else-if="message" class="error" role="alert">{{ message }}</p>
      <template v-else>
        <WarriorList :warriors="warriors" />
        <div v-if="previous || next" class="pagination">
          <button type="button" class="secondary" :disabled="!previous" @click="fetchWarriors(page - 1)">Назад</button>
          <span>Страница {{ page }}</span>
          <button type="button" class="secondary" :disabled="!next" @click="fetchWarriors(page + 1)">Далее</button>
        </div>
      </template>
    </section>
    <WarriorForm @created="router.push({ name: 'warrior', params: { id: $event } })" />
  </div>
</template>
