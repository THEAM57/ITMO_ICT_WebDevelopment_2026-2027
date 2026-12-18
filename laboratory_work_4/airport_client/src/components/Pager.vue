<script setup>
defineProps({ data: Object, page: Number, busy: Boolean })
defineEmits(['page'])
</script>

<template>
  <div class="pager">
    <span>Всего: {{ data.count }}</span>
    <div v-if="data.previous || data.next" class="actions">
      <v-btn variant="outlined" size="small" :disabled="busy || !data.previous" @click="$emit('page', page - 1)">Назад</v-btn>
      <span>{{ page }}</span>
      <v-btn variant="outlined" size="small" :disabled="busy || !data.next" @click="$emit('page', page + 1)">Далее</v-btn>
    </div>
  </div>
</template>
