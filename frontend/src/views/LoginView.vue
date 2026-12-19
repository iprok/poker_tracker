<script setup lang="ts">
import { computed, onMounted, shallowRef } from 'vue'
import { Send } from 'lucide-vue-next'
import { useRoute, useRouter } from 'vue-router'
import BrandMark from '@/components/BrandMark.vue'
import DevLoginForm from '@/components/DevLoginForm.vue'
import LocaleSwitcher from '@/components/LocaleSwitcher.vue'
import { authService } from '@/services/authService'
import type { AuthConfig } from '@/types/api'
import { APP_NAME } from '@/utils/brand'
import { errorMessage } from '@/utils/errorMessages'
import { safeRedirect } from '@/utils/safeRedirect'

const STEPS = ['auth.login.step1', 'auth.login.step2', 'auth.login.step3'] as const

const base = import.meta.env.BASE_URL
const route = useRoute()
const router = useRouter()

const redirect = computed(() => safeRedirect(route.query.redirect, router))
const loginHref = computed(() => authService.loginUrl(redirect.value))
// Показываем только известный код ошибки: текст из словаря, не из URL
const queryError = computed(() =>
  typeof route.query.error === 'string' ? errorMessage(route.query.error) : null,
)

const config = shallowRef<AuthConfig | null>(null)
onMounted(async () => {
  try {
    config.value = await authService.config()
  } catch {
    // Без конфига кнопка Telegram остаётся рабочей: сервер сам вернёт ошибку на экран входа
  }
})
const telegramDisabled = computed(() => config.value !== null && !config.value.telegram_enabled)

async function onDevDone(): Promise<void> {
  await router.replace(redirect.value)
}
</script>

<template>
  <main class="min-h-dvh lg:flex">
    <div class="relative h-72 overflow-hidden sm:h-96 lg:sticky lg:top-0 lg:h-dvh lg:flex-1">
      <img
        :src="`${base}images/poker-table.webp`"
        :srcset="`${base}images/poker-table-960.webp 960w, ${base}images/poker-table.webp 1672w`"
        sizes="(min-width: 1024px) max(60vw, 178vh), 100vw"
        width="1672"
        height="941"
        alt=""
        fetchpriority="high"
        decoding="async"
        class="size-full object-cover object-[45%_50%]"
      />
      <div
        aria-hidden="true"
        class="absolute inset-0 bg-linear-to-t from-background via-background/40 to-transparent lg:bg-linear-to-r lg:from-transparent lg:via-background/30 lg:to-background"
      />
      <div
        aria-hidden="true"
        class="absolute inset-x-0 bottom-0 hidden h-1/2 bg-linear-to-t from-background/90 via-background/50 to-transparent lg:block"
      />
      <div class="absolute bottom-10 left-10 hidden max-w-md lg:block">
        <p class="text-3xl font-bold text-balance">{{ $t('auth.login.heroTitle') }}</p>
        <p class="mt-3 leading-relaxed text-pretty text-muted-foreground">
          {{ $t('auth.login.heroText') }}
        </p>
      </div>
    </div>

    <div
      class="px-safe relative -mt-16 flex flex-col pb-[calc(var(--safe-bottom)+1.5rem)] lg:mt-0 lg:w-full lg:max-w-xl lg:justify-center lg:px-12 lg:py-10"
    >
      <div class="mx-auto flex w-full max-w-sm flex-col gap-6">
        <div class="flex flex-col items-center text-center">
          <BrandMark large />
          <h1 class="mt-4 text-4xl font-extrabold tracking-tight text-balance">{{ APP_NAME }}</h1>
          <p class="mt-2 text-muted-foreground">{{ $t('auth.login.tagline') }}</p>
        </div>

        <p
          v-if="queryError"
          class="rounded-xl border border-destructive/40 bg-destructive/10 p-3 text-center text-destructive"
          role="alert"
        >
          {{ queryError }}
        </p>

        <div class="flex flex-col gap-2">
          <a
            :href="telegramDisabled ? undefined : loginHref"
            :aria-disabled="telegramDisabled || undefined"
            class="flex h-14 w-full items-center justify-center gap-2 rounded-full bg-primary px-6 font-semibold text-primary-foreground shadow-lg shadow-primary/20 transition-colors hover:bg-primary/90 aria-disabled:pointer-events-none aria-disabled:opacity-50 aria-disabled:shadow-none"
          >
            <Send class="size-5" aria-hidden="true" />
            {{ $t('auth.login.telegram') }}
          </a>
          <p v-if="telegramDisabled" class="text-center text-xs text-muted-foreground">
            {{ $t('auth.login.telegramDisabled') }}
          </p>
        </div>

        <section
          aria-labelledby="how-title"
          class="rounded-2xl border border-border bg-card/80 p-4 backdrop-blur sm:p-6"
        >
          <h2 id="how-title" class="text-base font-semibold">{{ $t('auth.login.howTitle') }}</h2>
          <ol class="mt-4 flex flex-col gap-3">
            <li v-for="(step, index) in STEPS" :key="step" class="flex items-start gap-3">
              <span
                aria-hidden="true"
                class="flex size-7 shrink-0 items-center justify-center rounded-full bg-primary text-sm font-bold text-primary-foreground"
              >
                {{ index + 1 }}
              </span>
              <span class="pt-0.5 text-sm leading-relaxed text-pretty">{{ $t(step) }}</span>
            </li>
          </ol>
        </section>

        <p class="text-center text-xs leading-relaxed text-pretty text-muted-foreground">
          {{ $t('auth.login.noPassword') }}
        </p>

        <LocaleSwitcher />

        <DevLoginForm
          v-if="config?.dev_login_enabled"
          :users="config.dev_users"
          @done="onDevDone"
        />
      </div>
    </div>
  </main>
</template>
