<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { useGameStore } from '@/stores/game'
import { useTournamentStore } from '@/stores/tournament'
import { NAV_ITEMS, isNavActive, type NavItem } from './navItems'

withDefaults(defineProps<{ variant?: 'tabbar' | 'sidebar' }>(), { variant: 'tabbar' })

const route = useRoute()
const { t } = useI18n()
const gameStore = useGameStore()
const tournamentStore = useTournamentStore()

/** Подпись точки «что-то идёт» для скринридеров; нет подписи — нет точки. */
const dots = computed<Partial<Record<NavItem['to'], string>>>(() => ({
  '/': gameStore.game ? t('nav.dots.game') : undefined,
  '/tournaments': tournamentStore.running
    ? t('nav.dots.tournamentRunning')
    : tournamentStore.registrationOpen
      ? t('nav.dots.tournamentRegistration')
      : undefined,
}))
</script>

<template>
  <nav
    v-if="variant === 'tabbar'"
    :aria-label="t('nav.mainNavigation')"
    data-testid="tabbar"
    class="pb-safe pl-safe pr-safe fixed inset-x-0 bottom-0 z-30 border-t border-border bg-sidebar md:hidden"
  >
    <ul class="flex">
      <li v-for="item in NAV_ITEMS" :key="item.to" class="flex-1">
        <RouterLink
          :to="item.to"
          :aria-current="isNavActive(item, route) ? 'page' : undefined"
          class="group flex min-h-16 flex-col items-center justify-center gap-1 text-xs font-semibold text-muted-foreground transition-colors aria-[current=page]:text-primary"
        >
          <span
            class="relative flex h-7 w-14 items-center justify-center rounded-full transition-colors group-aria-[current=page]:bg-primary/15"
          >
            <component :is="item.icon" class="size-5" aria-hidden="true" />
            <span
              v-if="dots[item.to]"
              data-testid="active-dot"
              class="absolute top-0.5 right-3 size-2 rounded-full bg-gold ring-2 ring-sidebar"
            >
              <span class="sr-only">{{ dots[item.to] }}</span>
            </span>
          </span>
          <span>{{ t(item.label) }}</span>
        </RouterLink>
      </li>
    </ul>
  </nav>

  <nav v-else :aria-label="t('nav.mainNavigation')" data-testid="sidebar-nav">
    <ul class="flex flex-col gap-1">
      <li v-for="item in NAV_ITEMS" :key="item.to">
        <RouterLink
          :to="item.to"
          :aria-current="isNavActive(item, route) ? 'page' : undefined"
          class="flex min-h-11 items-center gap-3 rounded-xl px-4 py-3 text-sm font-semibold text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground aria-[current=page]:bg-primary/15 aria-[current=page]:text-primary"
        >
          <component :is="item.icon" class="size-5 shrink-0" aria-hidden="true" />
          <span class="flex-1">{{ t(item.label) }}</span>
          <span v-if="dots[item.to]" data-testid="active-dot" class="size-2 rounded-full bg-gold">
            <span class="sr-only">{{ dots[item.to] }}</span>
          </span>
        </RouterLink>
      </li>
    </ul>
  </nav>
</template>
