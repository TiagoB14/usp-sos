import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Em desenvolvimento, o Vite repassa /api e /media para o Django (porta 8000).
// No build, os arquivos ficam em /static/, de onde o Django (WhiteNoise) os serve.
// Para publicar o frontend separado (Render Static Site), use VITE_BASE=/ no build.
export default defineConfig(({ command }) => ({
  plugins: [react()],
  base: command === 'build' ? process.env.VITE_BASE || '/static/' : '/',
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/media': 'http://127.0.0.1:8000',
    },
  },
}))
