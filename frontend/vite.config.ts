import { defineConfig } from "vitest/config";
import tailwind from "@tailwindcss/vite";
export default defineConfig({
  build: {
    rollupOptions: { input: { app: "index.html", coverage: "coverage.html" } },
  },
  plugins: [tailwind()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: { "/api/v1/public/": "http://127.0.0.1:8000" },
  },
  test: { environment: "jsdom" },
});
