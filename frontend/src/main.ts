import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { registerSW } from 'virtual:pwa-register'
import App from './App.vue'
import { detectLocale, i18n, setLocale } from './i18n'
import { router } from './router'
import { createUnauthorizedHandler } from './router/onUnauthorized'
import { setUnauthorizedHandler } from './services/http'
import './assets/styles/tokens.css'

registerSW({ immediate: true })
setLocale(detectLocale(), false)

const app = createApp(App).use(createPinia()).use(i18n).use(router)
setUnauthorizedHandler(createUnauthorizedHandler(router))
app.mount('#app')
