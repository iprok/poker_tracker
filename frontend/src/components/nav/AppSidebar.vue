<script setup lang="ts">
import PlayerAvatar from '@/components/PlayerAvatar.vue'
import BrandMark from '@/components/BrandMark.vue'
import { useAuthStore } from '@/stores/auth'
import { APP_NAME } from '@/utils/brand'
import AppNav from './AppNav.vue'

const auth = useAuthStore()
</script>

<template>
  <aside
    class="sticky top-0 hidden h-dvh w-64 shrink-0 flex-col gap-8 border-r border-border bg-sidebar p-5 pt-[max(1.25rem,var(--safe-top))] md:flex"
  >
    <RouterLink to="/" class="flex items-center gap-3 rounded-xl">
      <BrandMark />
      <span class="text-lg font-extrabold tracking-tight">{{ APP_NAME }}</span>
    </RouterLink>

    <div class="flex-1">
      <AppNav variant="sidebar" />
    </div>

    <RouterLink
      v-if="auth.user"
      to="/profile"
      data-testid="sidebar-user"
      class="flex items-center gap-3 rounded-xl border border-border bg-card p-3 transition-colors hover:bg-secondary aria-[current=page]:border-primary/40"
      :aria-current="$route.path === '/profile' ? 'page' : undefined"
    >
      <PlayerAvatar
        :name="auth.user.name"
        :photo-url="null"
        :player-id="String(auth.user.telegram_id)"
        :size="40"
      />
      <span class="min-w-0 flex-1">
        <span class="block truncate text-sm font-semibold">{{ auth.user.name }}</span>
        <span class="block text-xs text-muted-foreground">{{ $t('common.profile') }}</span>
      </span>
    </RouterLink>
  </aside>
</template>
