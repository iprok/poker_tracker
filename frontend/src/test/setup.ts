import { config } from '@vue/test-utils'
import { i18n, setLocale } from '@/i18n'

// jsdom говорит по-английски; тесты проверяют русские тексты — язык по умолчанию
setLocale('ru', false)
config.global.plugins.push(i18n)
