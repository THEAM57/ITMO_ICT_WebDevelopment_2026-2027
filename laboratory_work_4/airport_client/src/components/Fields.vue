<script setup>
defineProps({ fields: { type: Array, required: true }, values: { type: Object, required: true } })
</script>

<template>
  <div class="form-grid">
    <label v-for="field in fields" :key="field.key" class="field" :class="{ wide: field.wide, checkbox: field.type === 'checkbox' }">
      <input v-if="field.type === 'checkbox'" v-model="values[field.key]" type="checkbox">
      <span>{{ field.label }}</span>
      <select v-if="field.options" v-model="values[field.key]" :required="field.required !== false">
        <option value="">{{ field.required === false ? 'Не выбрано' : 'Выберите значение' }}</option>
        <option v-for="option in field.options" :key="option.value" :value="option.value">{{ option.label }}</option>
      </select>
      <textarea v-else-if="field.type === 'textarea'" v-model="values[field.key]" rows="3" :required="field.required !== false" />
      <input v-else-if="field.type !== 'checkbox'" v-model="values[field.key]" :type="field.type || 'text'"
        :required="field.required !== false" :min="field.min" :max="field.max" :step="field.step"
        :maxlength="field.maxlength" :autocomplete="field.autocomplete">
      <small v-if="field.hint">{{ field.hint }}</small>
    </label>
  </div>
</template>
