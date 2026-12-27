<script setup lang="ts">
import { onMounted } from 'vue'
import AppHeader from '@/components/AppHeader.vue'
import AppNav from '@/components/nav/AppNav.vue'
import AppSidebar from '@/components/nav/AppSidebar.vue'
import ToastHost from '@/components/ToastHost.vue'
import { useGameStore } from '@/stores/game'
import { useTournamentStore } from '@/stores/tournament'

const base = import.meta.env.BASE_URL
const gameStore = useGameStore()
const tournamentStore = useTournamentStore()

// Индикаторы идущей игры и открытого турнира в навигации — на любой вкладке
onMounted(() => {
  void gameStore.refresh()
  void tournamentStore.refresh()
})
</script>

<template>
  <div class="relative isolate min-h-dvh md:flex">
    <!-- Фон кабинета — тот же стол, что на входе: фиксированный и затемнённый -->
    <div aria-hidden="true" class="pointer-events-none fixed inset-0 -z-10 bg-background">
      <img
        :src="`${base}images/poker-table.webp`"
        :srcset="`${base}images/poker-table-960.webp 960w, ${base}images/poker-table.webp 1672w`"
        sizes="(orientation: portrait) 178vh, 100vw"
        width="1672"
        height="941"
        alt=""
        decoding="async"
        class="size-full object-cover object-[45%_50%] opacity-30"
      />
      <div
        class="absolute inset-0 bg-linear-to-b from-background/70 via-background/60 to-background/95"
      />
    </div>
    <AppSidebar />
    <div class="flex min-h-dvh min-w-0 flex-1 flex-col">
      <AppHeader />
      <main
        class="px-safe flex-1 pt-4 pb-[calc(var(--spacing-nav)+var(--safe-bottom)+1.5rem)] md:px-6 md:pt-6 md:pb-10 lg:px-10 lg:pt-10"
      >
        <div class="mx-auto w-full max-w-5xl">
          <RouterView />
        </div>
      </main>
    </div>
    <AppNav variant="tabbar" />
    <ToastHost />
  </div>
</template>
