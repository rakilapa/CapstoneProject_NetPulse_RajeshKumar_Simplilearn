import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/auth": "http://127.0.0.1:8001",
      "/devices": "http://127.0.0.1:8001",
      "/analytics": "http://127.0.0.1:8001",
      "/alerts": "http://127.0.0.1:8001",
    },
  },
});
