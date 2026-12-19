<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { ArrowLeft } from 'lucide-vue-next'
import PlayerAvatar from '@/components/PlayerAvatar.vue'
import RefreshButton from '@/components/RefreshButton.vue'
import { useBackNavigation } from '@/composables/useBackNavigation'
import { useAuthStore } from '@/stores/auth'
import { APP_NAME } from '@/utils/brand'

const route = useRoute()
const auth = useAuthStore()
const { visible: canGoBack, goBack } = useBackNavigation()

const { t } = useI18n()
const title = computed(() => (route.meta.title ? t(route.meta.title) : APP_NAME))
const showProfileButton = computed(() => !!auth.user && route.path !== '/profile')
</script>

<template>
  <header class="pt-safe border-b border-border bg-background/50 backdrop-blur-sm">
    <div class="px-safe py-3 md:px-6 md:py-5 lg:px-10">
      <div class="mx-auto flex max-w-5xl items-center gap-3">
        <div class="flex min-w-0 flex-1 items-center gap-1">
          <button
            v-if="canGoBack"
            type="button"
            class="-ml-3 flex size-11 shrink-0 items-center justify-center rounded-xl text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground"
            :aria-label="$t('common.back')"
            @click="goBack"
          >
            <ArrowLeft class="size-5" aria-hidden="true" />
          </button>
          <div class="min-w-0">
            <h1 class="truncate text-2xl font-bold">{{ title }}</h1>
            <p v-if="route.meta.subtitle" class="truncate text-sm text-muted-foreground">
              {{ $t(route.meta.subtitle) }}
            </p>
          </div>
        </div>
        <RefreshButton :class="showProfileButton ? 'md:-mr-3' : '-mr-3'" />
        <RouterLink
          v-if="showProfileButton && auth.user"
          to="/profile"
          :aria-label="$t('common.profile')"
          data-testid="header-profile"
          class="-mr-1 flex size-11 shrink-0 items-center justify-center rounded-full md:hidden"
        >
          <PlayerAvatar
            :name="auth.user.name"
            :photo-url="null"
            :player-id="String(auth.user.telegram_id)"
            :size="36"
          />
        </RouterLink>
      </div>
    </div>
  </header>
</template>
