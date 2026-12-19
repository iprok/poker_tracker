<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { AVATAR_INK, avatarColor } from '@/utils/avatar'

const props = withDefaults(
  defineProps<{
    name: string
    photoUrl: string | null
    /** id игрока: от него детерминированно зависит цвет круга. */
    playerId?: string
    size?: number
  }>(),
  { playerId: undefined, size: 48 },
)

const failed = ref(false)
watch(
  () => props.photoUrl,
  () => (failed.value = false),
)

const initials = computed(() => {
  const parts = props.name.trim().split(/\s+/).filter(Boolean)
  const letters = parts.slice(0, 2).map((p) => Array.from(p)[0])
  return letters.join('').toUpperCase() || '?'
})

const color = computed(() => avatarColor(props.playerId ?? props.name))
</script>

<template>
  <!-- Декоративно (DESIGN §5): имя игрока всегда написано рядом текстом -->
  <img
    v-if="photoUrl && !failed"
    :src="photoUrl"
    alt=""
    aria-hidden="true"
    :width="size"
    :height="size"
    referrerpolicy="no-referrer"
    loading="lazy"
    class="shrink-0 rounded-full bg-secondary object-cover"
    :style="{ width: `${size}px`, height: `${size}px` }"
    @error="failed = true"
  />
  <span
    v-else
    aria-hidden="true"
    class="flex shrink-0 items-center justify-center rounded-full font-bold select-none"
    :style="{
      width: `${size}px`,
      height: `${size}px`,
      fontSize: `${Math.round(size / 2.5)}px`,
      backgroundColor: color,
      color: AVATAR_INK,
    }"
  >
    {{ initials }}
  </span>
</template>
