<script lang="ts">
// Общий для всех листов: при стеке из двух листов scroll восстанавливается лишь когда закрылся последний,
// а Escape/Tab обрабатывает только верхний.
let scrollLocks = 0
let originalOverflow = ''
const stack: symbol[] = []
</script>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'

defineOptions({ inheritAttrs: false })

const props = withDefaults(
  defineProps<{
    open: boolean
    label: string
    /** Идёт действие: закрытие по Esc и по клику на фон запрещено. */
    locked?: boolean
    panelClass?: string
  }>(),
  { locked: false, panelClass: '' },
)

const emit = defineEmits<{ close: [] }>()

const sheet = ref<HTMLElement | null>(null)
let previouslyFocused: HTMLElement | null = null
let active = false
const id = Symbol('sheet')

const FOCUSABLE =
  'button:not([disabled]), [href], input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])'

function requestClose(): void {
  if (!props.locked) emit('close')
}

function onKeydown(event: KeyboardEvent): void {
  if (stack[stack.length - 1] !== id) return
  if (event.key === 'Escape') {
    requestClose()
    return
  }
  if (event.key !== 'Tab' || !sheet.value) return
  const nodes = Array.from(sheet.value.querySelectorAll<HTMLElement>(FOCUSABLE))
  if (nodes.length === 0) {
    event.preventDefault()
    return
  }
  const first = nodes[0]
  const last = nodes[nodes.length - 1]
  const current = document.activeElement
  if (!sheet.value.contains(current)) {
    event.preventDefault()
    first.focus()
  } else if (event.shiftKey && current === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && current === last) {
    event.preventDefault()
    first.focus()
  }
}

async function activate(): Promise<void> {
  if (active) return
  active = true
  previouslyFocused = document.activeElement as HTMLElement | null
  document.addEventListener('keydown', onKeydown)
  stack.push(id)
  if (scrollLocks++ === 0) originalOverflow = document.body.style.overflow
  document.body.style.overflow = 'hidden'
  await nextTick()
  // Элемент с data-autofocus (например, безопасная кнопка «Отмена») получает фокус первым
  const target =
    sheet.value?.querySelector<HTMLElement>('[data-autofocus]') ??
    sheet.value?.querySelector<HTMLElement>(FOCUSABLE)
  target?.focus()
}

function deactivate(): void {
  if (!active) return
  active = false
  document.removeEventListener('keydown', onKeydown)
  // Фокус возвращаем только при закрытии верхнего листа: нижний не отбирает его у верхнего
  const wasTop = stack[stack.length - 1] === id
  const index = stack.indexOf(id)
  if (index !== -1) stack.splice(index, 1)
  if (--scrollLocks === 0) document.body.style.overflow = originalOverflow
  if (wasTop) previouslyFocused?.focus()
  previouslyFocused = null
}

watch(
  () => props.open,
  (isOpen) => (isOpen ? activate() : deactivate()),
  { immediate: true },
)

onBeforeUnmount(deactivate)
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="fixed inset-0 z-50 flex items-end justify-center">
      <div data-testid="backdrop" class="absolute inset-0 bg-sidebar/80" @click="requestClose" />
      <div
        ref="sheet"
        role="dialog"
        aria-modal="true"
        :aria-label="label"
        class="px-safe relative w-full max-w-lg rounded-t-2xl border border-b-0 border-border bg-card pt-3 pb-[calc(var(--safe-bottom)+1rem)] sm:mb-6 sm:rounded-2xl sm:border-b sm:pb-6"
        :class="panelClass"
      >
        <div aria-hidden="true" class="mx-auto mb-4 h-1 w-10 rounded-full bg-border sm:hidden" />
        <slot />
      </div>
    </div>
  </Teleport>
</template>
