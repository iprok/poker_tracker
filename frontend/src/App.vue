<script setup lang="ts">
import { watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import StateView from '@/components/StateView.vue'
import { useAuthStore } from '@/stores/auth'
import { documentTitle } from '@/utils/brand'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const { t, locale } = useI18n()

// Заголовок вкладки ставит router.afterEach; при смене языка его надо перевести на месте
watch(locale, () => {
  document.title = documentTitle(route.meta.title ? t(route.meta.title) : undefined)
})

async function retry(): Promise<void> {
  await auth.ensureLoaded()
  // Повторно прогоняем guard для текущего адреса (anonymous -> /login и т.п.)
  const { path, query, hash } = route
  await router.replace({ path, query, hash, force: true })
}
</script>

<template>
  <main
    v-if="auth.status === 'error'"
    class="pt-safe px-safe flex min-h-dvh items-center justify-center"
  >
    <div class="w-full max-w-md">
      <StateView :is-loading="false" :error="auth.error" :is-empty="false" @retry="retry" />
    </div>
  </main>
  <RouterView v-else />
</template>
