<script setup lang="ts">
withDefaults(defineProps<{ large?: boolean }>(), { large: false })
</script>

<template>
  <!-- Золотая фишка с пиками и радиальным бликом (DESIGN §4) -->
  <span
    aria-hidden="true"
    class="relative flex shrink-0 items-center justify-center rounded-full border-dashed border-foreground/70 bg-gold bg-radial-[at_30%_25%] from-foreground/60 via-gold via-45% to-gold"
    :class="large ? 'size-20 border-4 shadow-lg shadow-gold/20 sm:size-24' : 'size-10 border-2'"
  >
    <span
      class="flex items-center justify-center rounded-full bg-foreground leading-none text-background"
      :class="large ? 'size-11 text-2xl sm:size-12' : 'size-5 text-xs'"
    >
      ♠
    </span>
  </span>
</template>
