<script setup lang="ts">
withDefaults(defineProps<{ id?: string; as?: string }>(), { id: undefined, as: 'h2' })
</script>

<template>
  <div class="mb-4 flex items-center justify-between gap-3">
    <component :is="as" :id="id" class="min-w-0 text-base font-semibold text-balance">
      <slot />
    </component>
    <div v-if="$slots.hint" class="shrink-0 text-sm text-muted-foreground">
      <slot name="hint" />
    </div>
  </div>
</template>
