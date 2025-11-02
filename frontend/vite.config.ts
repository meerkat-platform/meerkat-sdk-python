import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  base: './', // Use relative paths for embedded build
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  build: {
    outDir: '../meerkat/local/ui/dist',
    emptyOutDir: true,
    rollupOptions: {
      output: {
        manualChunks: undefined, // Single bundle for smaller size
      },
    },
  },
})
