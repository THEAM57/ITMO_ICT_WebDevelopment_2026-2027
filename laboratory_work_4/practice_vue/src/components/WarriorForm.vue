<script setup>
import { reactive, ref } from 'vue'
import { api, errorMessage } from '../api'

const emit = defineEmits(['created'])
const warrior = reactive({ name: '', race: '', level: 0 })
const pending = ref(false)
const message = ref('')

async function createWarrior() {
  if (!warrior.name.trim()) {
    message.value = 'Введите имя воина.'
    return
  }
  pending.value = true
  message.value = ''
  try {
    const { data } = await api.post('/practice/warriors/', {
      name: warrior.name.trim(),
      race: warrior.race,
      level: warrior.level,
    })
    emit('created', data.id)
  } catch (error) {
    message.value = errorMessage(error)
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <form class="panel" @submit.prevent="createWarrior">
    <h2>Создать воина</h2>
    <label>Имя <input v-model="warrior.name" required maxlength="120"></label>
    <label>Раса
      <select v-model="warrior.race" required>
        <option value="" disabled>Выберите расу</option>
        <option value="s">Студент</option>
        <option value="d">Разработчик</option>
        <option value="t">Тимлид</option>
      </select>
    </label>
    <div class="level">
      <button type="button" class="secondary" aria-label="Уменьшить уровень" :disabled="warrior.level === 0" @click="warrior.level--">−</button>
      <span>Уровень {{ warrior.level }}</span>
      <button type="button" class="secondary" aria-label="Увеличить уровень" @click="warrior.level++">+</button>
    </div>
    <p v-if="message" class="error" role="alert">{{ message }}</p>
    <button :disabled="pending">Создать</button>
  </form>
</template>
