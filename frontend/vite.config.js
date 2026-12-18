import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Backend (Flask) address used by the dev-server proxy.
const BACKEND = process.env.VULNMART_BACKEND || "http://127.0.0.1:5000";

// Paths owned by the Flask backend. Everything else is handled by React Router.
const backendPaths = ["/api", "/uploads", "/logs", "/mock", "/redirect"];

export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: Object.fromEntries(backendPaths.map((p) => [p, { target: BACKEND, changeOrigin: true }])),
  },
  build: {
    outDir: "dist",
    // [A05] Source maps shipped to production -> full original source (and its comments) is public
    sourcemap: true,
  },
});
