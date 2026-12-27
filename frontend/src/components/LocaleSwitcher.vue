<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import SegmentedControl from '@/components/SegmentedControl.vue'
import { LOCALES, LOCALE_LABELS, setLocale, type Locale } from '@/i18n'

const { t, locale } = useI18n()

const options = LOCALES.map((value) => ({ value, label: LOCALE_LABELS[value] }))
const model = computed<Locale>({
  get: () => locale.value as Locale,
  set: (value) => setLocale(value),
})
</script>

<template>
  <SegmentedControl v-model="model" :options="options" :label="t('common.language')" />
</template>
