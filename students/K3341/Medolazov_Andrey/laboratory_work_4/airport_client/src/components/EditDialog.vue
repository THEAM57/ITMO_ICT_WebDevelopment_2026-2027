<script setup>
import { reactive, ref } from 'vue'
import { messageFor } from '../api'
import Fields from './Fields.vue'

const props = defineProps({
  title: { type: String, required: true },
  fields: { type: Array, required: true },
  initial: { type: Object, default: () => ({}) },
  save: { type: Function, required: true },
})
const emit = defineEmits(['close', 'saved'])
const values = reactive(Object.fromEntries(props.fields.map((field) => [
  field.key, props.initial[field.key] ?? field.default ?? (field.type === 'checkbox' ? false : ''),
])))
const saving = ref(false)
const error = ref('')

async function submit() {
  if (saving.value) return
  saving.value = true
  error.value = ''
  try {
    const payload = { ...values }
    for (const field of props.fields) {
      if (field.type === 'number' && payload[field.key] !== '') payload[field.key] = Number(payload[field.key])
      if (field.type === 'number' && field.required === false && payload[field.key] === '') payload[field.key] = null
    }
    const result = await props.save(payload)
    emit('saved', result)
    emit('close')
  } catch (exception) {
    error.value = messageFor(exception, props.fields)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <v-dialog :model-value="true" :persistent="saving" max-width="590" aria-labelledby="edit-title"
    @update:model-value="(value) => { if (!value) emit('close') }">
    <form class="dialog" @submit.prevent="submit">
      <h2 id="edit-title">{{ title }}</h2>
      <Fields :fields="fields" :values="values" />
      <v-alert v-if="error" type="error" variant="tonal" class="notice">{{ error }}</v-alert>
      <div class="actions dialog-actions">
        <v-btn variant="text" :disabled="saving" @click="emit('close')">Закрыть</v-btn>
        <v-btn color="primary" type="submit" :loading="saving">Сохранить</v-btn>
      </div>
    </form>
  </v-dialog>
</template>
