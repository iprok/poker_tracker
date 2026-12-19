<script setup lang="ts">
import { ref } from 'vue'
import { LogOut } from 'lucide-vue-next'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import BottomSheetConfirm from '@/components/BottomSheetConfirm.vue'
import LocaleSwitcher from '@/components/LocaleSwitcher.vue'
import PlayerAvatar from '@/components/PlayerAvatar.vue'
import BaseCard from '@/components/ui/BaseCard.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const { t } = useI18n()
const confirmOpen = ref(false)
const loading = ref(false)
const logoutError = ref<string | null>(null)

function openConfirm(): void {
  logoutError.value = null
  confirmOpen.value = true
}

async function logout(): Promise<void> {
  loading.value = true
  logoutError.value = null
  try {
    await auth.logout()
  } catch {
    logoutError.value = t('auth.profile.logoutError')
    return
  } finally {
    loading.value = false
  }
  confirmOpen.value = false
  await router.replace('/login')
}
</script>

<template>
  <section v-if="auth.user" class="mx-auto flex max-w-xl flex-col gap-4 md:gap-6">
    <BaseCard as="div" class="flex items-center gap-4">
      <PlayerAvatar
        :name="auth.user.name"
        :photo-url="null"
        :player-id="String(auth.user.telegram_id)"
        :size="72"
      />
      <div class="min-w-0">
        <h2 class="truncate text-2xl font-bold">{{ auth.user.name }}</h2>
        <p v-if="auth.user.username" class="truncate text-muted-foreground">
          @{{ auth.user.username }}
        </p>
        <p class="mt-1 text-sm text-muted-foreground tabular-nums">
          {{ t('auth.profile.telegramId', { id: auth.user.telegram_id }) }}
        </p>
      </div>
    </BaseCard>
    <BaseCard as="div" class="flex flex-col gap-2">
      <h3 class="text-sm font-semibold text-muted-foreground">{{ t('common.language') }}</h3>
      <LocaleSwitcher />
    </BaseCard>
    <button
      type="button"
      class="flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-secondary px-4 font-semibold text-destructive transition-colors hover:bg-card"
      @click="openConfirm"
    >
      <LogOut class="size-5" aria-hidden="true" />
      {{ t('auth.profile.logout') }}
    </button>
    <BottomSheetConfirm
      :open="confirmOpen"
      :title="t('auth.profile.logoutTitle')"
      :text="t('auth.profile.logoutText')"
      :confirm-label="t('auth.profile.logout')"
      danger
      :loading="loading"
      :error-text="logoutError ?? undefined"
      @confirm="logout"
      @cancel="confirmOpen = false"
    />
  </section>
</template>
