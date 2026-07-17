import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:7777",
      "/health": "http://127.0.0.1:7777"
    }
  },
  test: {
    environment: "jsdom",
    setupFiles: "./src/test-setup.ts",
    css: true
  }
});
