<script setup lang="ts">
import { ref } from 'vue'
import { RotateCw } from 'lucide-vue-next'
import { reloadPage } from '@/utils/reload'

// Живых обновлений (WebSocket) нет: свежие данные — по кнопке. В установленной PWA (особенно iOS)
// своей кнопки «обновить» у браузера нет.
const reloading = ref(false)

function refresh(): void {
  if (reloading.value) return
  reloading.value = true
  reloadPage()
}
</script>

<template>
  <button
    type="button"
    class="flex size-11 shrink-0 items-center justify-center rounded-xl text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground disabled:opacity-60"
    :aria-label="$t('common.refresh')"
    :title="$t('common.refresh')"
    data-testid="header-refresh"
    :disabled="reloading"
    :aria-busy="reloading"
    @click="refresh"
  >
    <RotateCw
      class="size-5"
      :class="reloading ? 'motion-safe:animate-spin' : undefined"
      aria-hidden="true"
    />
  </button>
</template>
