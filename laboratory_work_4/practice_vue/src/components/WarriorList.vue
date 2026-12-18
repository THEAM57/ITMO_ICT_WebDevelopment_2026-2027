<script setup>
defineProps({
  warriors: { type: Array, required: true },
})
</script>

<template>
  <ul class="warrior-list" v-if="warriors.length">
    <li v-for="warrior in warriors" :key="warrior.id">
      <RouterLink :to="{ name: 'warrior', params: { id: warrior.id } }">{{ warrior.name }}</RouterLink>
      <span>{{ warrior.race_name }} · уровень {{ warrior.level }}</span>
    </li>
  </ul>
  <p v-else>В списке пока нет воинов.</p>
</template>
