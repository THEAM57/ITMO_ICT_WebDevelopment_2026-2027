<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { mdiPlus } from '@mdi/js'
import { api, allOptions, messageFor, resourcePath, session } from '../api'
import { airportName, usePage } from '../data'
import { catalog } from '../catalog'
import EditDialog from '../components/EditDialog.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import Pager from '../components/Pager.vue'

const requested = useRoute().params.resource
const resource = Object.hasOwn(catalog, requested) ? requested : 'aircraft'
const spec = catalog[resource]
const { data, page, pending, problem, load } = usePage(resource)
const search = ref('')
const savedSearch = ref('')
const view = ref(null)
const edit = ref(null)
const removing = ref(null)
const loading = ref(false)
const actionError = ref('')
const textOf = (row, column) => typeof column === 'function' ? column(row) : row[column]

function filter() {
  savedSearch.value = search.value.trim()
  load({ search: savedSearch.value }, 1)
}

async function editor(record = null) {
  loading.value = true
  actionError.value = ''
  try {
    let choices
    if (resource === 'aircraft') {
      const [types, airlines] = await Promise.all([
        allOptions('aircraft-types', (item) => item.name), allOptions('airlines', (item) => item.name),
      ])
      choices = { types, airlines }
    }
    if (resource === 'routes') choices = { airports: await allOptions('airports', airportName) }
    edit.value = {
      title: record ? 'Редактировать · ' + spec.label(record) : 'Добавить запись',
      fields: spec.fields(choices),
      initial: record || {},
      save: (values) => api[record ? 'patch' : 'post'](resourcePath(resource, record?.id), values),
    }
  } catch (error) {
    actionError.value = messageFor(error)
  } finally {
    loading.value = false
  }
}

function refreshAfterDelete() {
  const target = page.value > 1 && data.value.results.length === 1 ? page.value - 1 : page.value
  load({ search: savedSearch.value }, target)
}

onMounted(filter)
</script>

<template>
  <div class="page-head"><h1>Справочники</h1>
    <v-btn v-if="session.user.is_staff" color="primary" :prepend-icon="mdiPlus" :loading="loading" @click="editor()">Добавить запись</v-btn>
  </div>
  <nav class="tabs" aria-label="Справочники">
    <RouterLink v-for="(item, key) in catalog" :key="key" :to="'/catalog/' + key" :class="{ active: resource === key }">{{ item.title }}</RouterLink>
  </nav>
  <v-alert v-if="actionError" type="error" variant="tonal" class="notice">{{ actionError }}</v-alert>
  <section class="panel">
    <form class="toolbar" @submit.prevent="filter">
      <label class="field grow"><span>Поиск в справочнике «{{ spec.title }}»</span><input v-model="search" type="search"></label>
      <v-btn type="submit" color="primary" variant="tonal" :disabled="pending">Найти</v-btn>
    </form>
    <v-progress-linear v-if="pending" indeterminate color="primary" aria-label="Загрузка справочника" />
    <v-alert v-if="problem" type="error" variant="tonal" class="notice">{{ problem }}</v-alert>
    <v-table v-else class="data-table">
      <thead><tr><th v-for="[label] in spec.columns" :key="label">{{ label }}</th><th v-if="session.user.is_staff">Действия</th></tr></thead>
      <tbody>
        <tr v-for="record in data.results" :key="record.id">
          <td v-for="([label, column], index) in spec.columns" :key="label">
            <button v-if="index === 0" type="button" class="plain-link" @click="view = record">{{ textOf(record, column) }}</button>
            <template v-else>{{ textOf(record, column) }}</template>
          </td>
          <td v-if="session.user.is_staff"><div class="actions">
            <v-btn size="small" variant="text" color="primary" :disabled="loading" @click="editor(record)">Изменить</v-btn>
            <v-btn size="small" variant="text" color="error" @click="removing = record">Удалить</v-btn>
          </div></td>
        </tr>
        <tr v-if="!data.results.length && !pending"><td :colspan="spec.columns.length + Number(session.user.is_staff)" class="empty">Записи не найдены.</td></tr>
      </tbody>
    </v-table>
    <Pager v-if="!problem" :data="data" :page="page" :busy="pending" @page="load({ search: savedSearch }, $event)" />
  </section>
  <v-dialog v-if="view" :model-value="true" max-width="550" aria-labelledby="record-heading" @update:model-value="view = null">
    <div class="dialog">
      <h2 id="record-heading">{{ spec.label(view) }}</h2>
      <dl class="facts">
        <div v-for="[label, column] in spec.columns" :key="label"><dt>{{ label }}</dt><dd>{{ textOf(view, column) }}</dd></div>
      </dl>
      <div class="actions dialog-actions"><v-btn variant="text" @click="view = null">Закрыть</v-btn></div>
    </div>
  </v-dialog>
  <EditDialog v-if="edit" v-bind="edit" @saved="load({ search: savedSearch })" @close="edit = null" />
  <ConfirmDialog v-if="removing" title="Удалить запись?" :text="spec.label(removing)" label="Удалить" color="error"
    :action="() => api.delete(resourcePath(resource, removing.id))" @done="refreshAfterDelete" @close="removing = null" />
</template>
