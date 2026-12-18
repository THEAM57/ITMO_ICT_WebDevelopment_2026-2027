<script setup>
import { ref } from 'vue'
import { messageFor } from '../api'

const props = defineProps({
  action: { type: Function, required: true },
  title: { type: String, required: true },
  text: { type: String, default: '' },
  label: { type: String, default: 'Подтвердить' },
  color: { type: String, default: 'primary' },
})
const emit = defineEmits(['close', 'done'])
const pending = ref(false)
const problem = ref('')

async function submit() {
  if (pending.value) return
  pending.value = true
  problem.value = ''
  try {
    await props.action()
    emit('done')
    emit('close')
  } catch (error) {
    problem.value = messageFor(error)
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <v-dialog :model-value="true" :persistent="pending" max-width="460" aria-labelledby="confirm-title"
    @update:model-value="(value) => { if (!value) emit('close') }">
    <div class="dialog">
      <h2 id="confirm-title">{{ title }}</h2>
      <p v-if="text">{{ text }}</p>
      <v-alert v-if="problem" type="error" variant="tonal" class="notice">{{ problem }}</v-alert>
      <div class="actions dialog-actions">
        <v-btn variant="text" :disabled="pending" @click="emit('close')">Назад</v-btn>
        <v-btn :color="color" :loading="pending" @click="submit">{{ label }}</v-btn>
      </div>
    </div>
  </v-dialog>
</template>
