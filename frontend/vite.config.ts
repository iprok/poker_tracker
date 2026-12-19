import { fileURLToPath, URL } from 'node:url'
import { loadEnv } from 'vite'
import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

// The backend serves the build under /app/ and the API under /api/ on the same origin
const BASE = '/app/'

export default defineConfig(({ mode }) => {
  // Variables without the VITE_ prefix never reach the client bundle
  const env = loadEnv(mode, process.cwd(), '')
  const apiTarget = env.DEV_API_TARGET || 'http://127.0.0.1:8000'
  return {
    base: BASE,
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
          start_url: BASE,
          scope: BASE,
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
          navigateFallbackDenylist: [/^\/api\//],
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
        '/api': { target: apiTarget, changeOrigin: false },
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
