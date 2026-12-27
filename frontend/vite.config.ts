import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath, URL } from 'node:url'
import { loadEnv } from 'vite'
import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

// Read at build time only. Never import config.json into the client bundle.
function urlPrefix(): string {
  const file = new URL('../config.json', import.meta.url)
  if (!existsSync(file)) return ''
  const { url_prefix: prefix = '' } = JSON.parse(readFileSync(file, 'utf8'))
  if (typeof prefix !== 'string' || !/^(?:\/[A-Za-z0-9_-]+)*\/?$/.test(prefix)) {
    throw new Error('config.json: "url_prefix" must be a URL path such as "/poker"')
  }
  return prefix.replace(/\/$/, '')
}

export default defineConfig(({ mode }) => {
  // Variables without the VITE_ prefix never reach the client bundle
  const env = loadEnv(mode, process.cwd(), '')
  const apiTarget = env.DEV_API_TARGET || 'http://127.0.0.1:8000'
  const prefix = urlPrefix()
  const base = prefix ? `${prefix}/` : '/app/'
  const apiBase = `${prefix}/api`
  return {
    base,
    define: { __API_BASE__: JSON.stringify(apiBase) },
    plugins: [
      vue(),
      tailwindcss(),
      VitePWA({
        registerType: 'autoUpdate',
        includeAssets: ['icons/apple-touch-icon.png'],
        manifest: {
          name: 'Poker Stats',
          short_name: 'Poker',
          description: 'Учёт домашних покерных игр: закупы, выходы, статистика и турниры',
          lang: 'ru',
          display: 'standalone',
          start_url: base,
          scope: base,
          background_color: '#121615',
          theme_color: '#121615',
          icons: [
            { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png' },
            { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png' },
            {
              src: 'icons/icon-maskable-512.png',
              sizes: '512x512',
              type: 'image/png',
              purpose: 'maskable',
            },
          ],
        },
        workbox: {
          // API responses are never cached and /api is never answered with index.html
          navigateFallbackDenylist: [new RegExp(`^${apiBase}(?:[/?]|$)`)],
          globPatterns: ['**/*.{js,css,html,svg,png,webp,woff2,webmanifest}'],
          cleanupOutdatedCaches: true,
        },
      }),
    ],
    resolve: {
      alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
    },
    server: {
      proxy: {
        [`${apiBase}/`]: { target: apiTarget, changeOrigin: false },
      },
    },
    test: {
      environment: 'jsdom',
      include: ['src/**/__tests__/*.spec.ts'],
      setupFiles: ['src/test/setup.ts'],
      coverage: {
        provider: 'v8',
        include: [
          'src/stores/**/*.ts',
          'src/composables/**/*.ts',
          'src/services/**/*.ts',
          'src/router/**/*.ts',
          'src/utils/**/*.ts',
        ],
        exclude: ['src/**/__tests__/**', 'src/router/index.ts'],
      },
    },
  }
})
