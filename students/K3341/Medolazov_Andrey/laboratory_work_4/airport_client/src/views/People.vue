<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { mdiPlus } from '@mdi/js'
import { api, resourcePath } from '../api'
import { usePage, today } from '../data'
import { crewFields, employeeFields } from '../peopleFields'
import EditDialog from '../components/EditDialog.vue'
import Pager from '../components/Pager.vue'

const props = defineProps({ section: { type: String, required: true } })
const router = useRouter()
const crew = props.section === 'crews'
const { data, page, pending, problem, load } = usePage(props.section)
const search = ref('')
const applied = ref('')
const create = ref(false)

function filter() {
  applied.value = search.value.trim()
  load({ search: applied.value }, 1)
}

async function save(values) {
  const { data: created } = await api.post(resourcePath(props.section), values)
  return created
}

const isWorking = (item) => item.employments.some((period) =>
  period.hired_at <= today() && (!period.dismissed_at || today() < period.dismissed_at),
)

onMounted(filter)
</script>

<template>
  <div class="page-head">
    <div><h1>{{ crew ? 'Экипажи' : 'Сотрудники' }}</h1></div>
    <v-btn color="primary" :prepend-icon="mdiPlus" @click="create = true">{{ crew ? 'Новый экипаж' : 'Новый сотрудник' }}</v-btn>
  </div>
  <section class="panel">
    <form class="toolbar" @submit.prevent="filter">
      <label class="field grow"><span>{{ crew ? 'Поиск по названию' : 'Поиск по ФИО или логину' }}</span><input v-model="search" type="search"></label>
      <v-btn type="submit" color="primary" variant="tonal" :disabled="pending">Найти</v-btn>
    </form>
    <v-progress-linear v-if="pending" color="primary" indeterminate aria-label="Загрузка записей" />
    <v-alert v-if="problem" type="error" variant="tonal" class="notice">{{ problem }}</v-alert>
    <v-table v-else class="data-table">
      <thead><tr><th>{{ crew ? 'Экипаж' : 'Сотрудник' }}</th><th>{{ crew ? 'Участники' : 'Образование' }}</th><th v-if="!crew">Занятость</th></tr></thead>
      <tbody>
        <tr v-for="item in data.results" :key="item.id">
          <td><RouterLink class="row-title" :to="'/' + section + '/' + item.id">{{ crew ? item.name : item.full_name }}</RouterLink></td>
          <td>{{ crew ? item.memberships.length : item.education }}</td><td v-if="!crew">{{ isWorking(item) ? 'Работает' : 'Нет активного периода' }}</td>
        </tr>
        <tr v-if="!data.results.length && !pending"><td :colspan="crew ? 2 : 3" class="empty">Записи не найдены.</td></tr>
      </tbody>
    </v-table>
    <Pager v-if="!problem" :data="data" :page="page" :busy="pending" @page="load({ search: applied }, $event)" />
  </section>
  <EditDialog v-if="create" :title="crew ? 'Новый экипаж' : 'Новый сотрудник'" :fields="crew ? crewFields : employeeFields" :save="save"
    @close="create = false" @saved="router.push('/' + section + '/' + $event.id)" />
</template>
