<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api, allOptions, messageFor, resourcePath } from '../api'
import { ROLES, optionsOf, useItem } from '../data'
import { crewFields } from '../peopleFields'
import EditDialog from '../components/EditDialog.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'

const id = useRoute().params.id
const { item: crew, problem, reload } = useItem('crews', id)
const edit = ref(null)
const removing = ref(null)
const error = ref('')
const loading = ref(false)

function rename() {
  edit.value = { title: 'Переименовать экипаж', fields: crewFields, initial: crew.value,
    save: (values) => api.patch(resourcePath('crews', id), values) }
}

async function editMember(member = null) {
  loading.value = true
  error.value = ''
  try {
    const employees = await allOptions('employees', (item) => item.full_name)
    const taken = new Set(crew.value.memberships.filter((item) => item.id !== member?.id).map((item) => item.employee))
    edit.value = {
      title: member ? 'Изменить участника' : 'Добавить участника',
      fields: [
        { key: 'employee', label: 'Сотрудник', options: employees.filter((item) => !taken.has(item.value)), wide: true },
        { key: 'role', label: 'Роль', options: optionsOf(ROLES), wide: true },
      ],
      initial: member || {},
      save: (values) => api[member ? 'patch' : 'post'](resourcePath('crew-members', member?.id), { ...values, crew: Number(id) }),
    }
  } catch (exception) {
    error.value = messageFor(exception)
  } finally {
    loading.value = false
  }
}

onMounted(reload)
</script>

<template>
  <RouterLink class="back" to="/crews">← Экипажи</RouterLink>
  <v-alert v-if="problem" type="error" variant="tonal" class="notice">{{ problem }}</v-alert>
  <v-progress-linear v-else-if="!crew" indeterminate color="primary" aria-label="Загрузка экипажа" />
  <template v-if="crew">
    <div class="page-head"><h1>{{ crew.name }}</h1><v-btn variant="outlined" @click="rename">Переименовать</v-btn></div>
    <v-alert v-if="error" type="error" variant="tonal" class="notice">{{ error }}</v-alert>
    <section class="panel section">
      <header class="section-head"><h2>Состав экипажа</h2><v-btn color="primary" :loading="loading" @click="editMember()">Добавить участника</v-btn></header>
      <v-table class="data-table">
        <thead><tr><th>Сотрудник</th><th>Роль</th><th>Действия</th></tr></thead>
        <tbody>
          <tr v-for="member in crew.memberships" :key="member.id">
            <td><RouterLink :to="'/employees/' + member.employee">{{ member.employee_details.full_name }}</RouterLink></td>
            <td>{{ ROLES[member.role] }}</td>
            <td><div class="actions">
              <v-btn variant="text" color="primary" size="small" :disabled="loading" @click="editMember(member)">Изменить</v-btn>
              <v-btn variant="text" color="error" size="small" @click="removing = member">Убрать</v-btn>
            </div></td>
          </tr>
          <tr v-if="!crew.memberships.length"><td colspan="3" class="empty">В экипаже пока нет участников.</td></tr>
        </tbody>
      </v-table>
    </section>
  </template>
  <EditDialog v-if="edit" v-bind="edit" @saved="reload" @close="edit = null" />
  <ConfirmDialog v-if="removing" title="Убрать сотрудника из экипажа?" :text="removing.employee_details.full_name" label="Убрать" color="error"
    :action="() => api.delete(resourcePath('crew-members', removing.id))" @done="reload" @close="removing = null" />
</template>
