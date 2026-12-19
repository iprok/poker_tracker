<script setup lang="ts">
withDefaults(defineProps<{ as?: string; flush?: boolean }>(), { as: 'section', flush: false })
</script>

<template>
  <!-- DESIGN §3: на 360px p-4, чтобы не терять ширину; карточку в карточку не кладём.
       flush — без внутренних отступов (таблица/список сами задают поля). -->
  <component
    :is="as"
    class="min-w-0 rounded-2xl border border-border bg-card/90 backdrop-blur-sm"
    :class="flush ? undefined : 'p-4 sm:p-6'"
  >
    <slot />
  </component>
</template>
