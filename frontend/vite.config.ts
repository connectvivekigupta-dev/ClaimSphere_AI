import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
  },
  server: {
    port: 5173,
    proxy: {
      "/claims": "http://localhost:8000",
      "/approvals": "http://localhost:8000",
      "/policies": "http://localhost:8000",
      "/chat": "http://localhost:8000",
      "/analytics": "http://localhost:8000",
      "/health": "http://localhost:8000",
      "/metrics": "http://localhost:8000",
      "/client-logs": "http://localhost:8000",
    },
  },
});
