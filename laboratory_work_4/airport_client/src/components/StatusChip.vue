<script setup>
import { STATUS, PLANES } from '../data'
defineProps({ value: String })
</script>

<template>
  <v-chip size="small" variant="flat" :class="'state state-' + value">{{ STATUS[value] || PLANES[value] || value }}</v-chip>
</template>
