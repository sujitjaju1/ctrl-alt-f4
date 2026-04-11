import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/analyze':   { target: 'http://localhost:8000', bypass: (req) => req.headers.accept?.includes('text/html') ? '/index.html' : null },
      '/compare':        { target: 'http://localhost:8000', bypass: (req) => req.headers.accept?.includes('text/html') ? '/index.html' : null },
      '/compare-smart':  { target: 'http://localhost:8000', bypass: (req) => req.headers.accept?.includes('text/html') ? '/index.html' : null },
      '/recommend': { target: 'http://localhost:8000', bypass: (req) => req.headers.accept?.includes('text/html') ? '/index.html' : null },
      '/dispute':   { target: 'http://localhost:8000', bypass: (req) => req.headers.accept?.includes('text/html') ? '/index.html' : null },
      '/history':   { target: 'http://localhost:8000', bypass: (req) => req.headers.accept?.includes('text/html') ? '/index.html' : null },
      '/profile':   { target: 'http://localhost:8000', bypass: (req) => req.headers.accept?.includes('text/html') ? '/index.html' : null },
    },
  },
})
