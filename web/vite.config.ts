import { defineConfig } from 'vitest/config'
import tailwind from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
export default defineConfig({
  plugins: [react(), tailwind()],
  server: {
    port: 5173,
    proxy: { '/api': { target: 'http://127.0.0.1:8000' } },
  },
  test: { environment: 'jsdom', include: ['src/**/*.test.ts*'] },
})
