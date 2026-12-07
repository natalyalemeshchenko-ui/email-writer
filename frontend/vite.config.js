import { defineConfig } from "vite"
import react from "@vitejs/plugin-react"
import tailwindcss from "@tailwindcss/vite"

// В Docker Compose сервис бэкенда доступен как http://backend:8000.
// Для npm run dev на своей машине: API_PROXY_TARGET=http://127.0.0.1:8000
const apiTarget = process.env.API_PROXY_TARGET || "http://backend:8000"

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: "0.0.0.0",
    port: 5173,
    proxy: {
      "/health": { target: apiTarget, changeOrigin: true },
      "/article": { target: apiTarget, changeOrigin: true, timeout: 60000 },
      "/email": { target: apiTarget, changeOrigin: true, timeout: 180000 },
      "/image": { target: apiTarget, changeOrigin: true, timeout: 180000 },
    },
  },
})
