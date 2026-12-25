import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    // The page calls /api on its own address and Vite passes it to FastAPI,
    // so there is no CORS setup and no backend URL in the code.
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
