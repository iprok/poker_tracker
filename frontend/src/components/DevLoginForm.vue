<script setup lang="ts">
import { ref } from 'vue'
import { useAuthStore } from '@/stores/auth'
import type { DevUser } from '@/types/api'
import { errorText } from '@/utils/errorMessages'

defineProps<{ users: DevUser[] }>()
const emit = defineEmits<{ done: [] }>()
const auth = useAuthStore()

// Cookie одна на браузер: чтобы быть обоими сразу — второй вход в другом браузере или инкогнито
const error = ref<string | null>(null)
const loading = ref<DevUser | null>(null)

function label(user: DevUser): string {
  return user.charAt(0).toUpperCase() + user.slice(1)
}

async function login(user: DevUser): Promise<void> {
  loading.value = user
  error.value = null
  try {
    await auth.devLogin(user)
    emit('done')
  } catch (e) {
    error.value = errorText(e)
  } finally {
    loading.value = null
  }
}
</script>

<template>
  <div class="flex flex-col gap-2 border-t border-border pt-4" data-testid="dev-login">
    <p class="text-sm text-muted-foreground">{{ $t('auth.login.devTitle') }}</p>
    <div class="grid grid-cols-3 gap-2">
      <button
        v-for="user in users"
        :key="user"
        type="button"
        :data-testid="`dev-login-${user}`"
        class="min-h-12 rounded-xl border border-gold/40 bg-gold/10 px-4 font-semibold text-gold transition-colors hover:bg-gold/20 disabled:opacity-50"
        :disabled="loading !== null"
        @click="login(user)"
      >
        {{ label(user) }}
      </button>
    </div>
    <p v-if="error" class="text-sm text-destructive" role="alert">{{ error }}</p>
  </div>
</template>
