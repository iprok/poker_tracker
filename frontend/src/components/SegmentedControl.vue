<script setup lang="ts" generic="T extends string">
const props = defineProps<{
  options: { value: T; label: string }[]
  label?: string
  disabled?: boolean
}>()
const model = defineModel<T>({ required: true })

function onKeydown(event: KeyboardEvent, index: number): void {
  if (props.disabled) return
  const step = ['ArrowRight', 'ArrowDown'].includes(event.key)
    ? 1
    : ['ArrowLeft', 'ArrowUp'].includes(event.key)
      ? -1
      : 0
  if (step === 0) return
  event.preventDefault()
  const count = props.options.length
  const next = (index + step + count) % count
  model.value = props.options[next].value
  const buttons = (event.currentTarget as HTMLElement).parentElement?.querySelectorAll<HTMLElement>(
    '[role="radio"]',
  )
  buttons?.[next]?.focus()
}
</script>

<template>
  <div role="radiogroup" :aria-label="label" class="flex gap-1 rounded-xl bg-secondary p-1">
    <button
      v-for="(option, index) in options"
      :key="option.value"
      type="button"
      role="radio"
      :aria-checked="model === option.value"
      :tabindex="model === option.value ? 0 : -1"
      :disabled="disabled"
      class="min-h-11 min-w-0 flex-1 rounded-lg px-2 text-sm font-semibold transition-colors disabled:opacity-50"
      :class="
        model === option.value
          ? 'bg-primary text-primary-foreground'
          : 'text-muted-foreground hover:bg-card hover:text-foreground'
      "
      @click="model = option.value"
      @keydown="onKeydown($event, index)"
    >
      {{ option.label }}
    </button>
  </div>
</template>
