<script setup lang="ts">
defineProps<{ id: string; suit: '♠' | '♥' | '♦' | '♣'; title: string; hint?: string }>()
</script>

<template>
  <header class="flex flex-col gap-1 border-b border-border pb-3">
    <h2 :id="id" class="flex items-center gap-2 text-xl font-extrabold tracking-tight sm:text-2xl">
      <span class="text-gold" aria-hidden="true">{{ suit }}</span>
      {{ title }}
    </h2>
    <p v-if="hint" class="text-sm text-pretty text-muted-foreground">{{ hint }}</p>
  </header>
</template>
