import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";

export default defineConfig(() => {
  const django = process.env.VITE_CLUB_DJANGO_ORIGIN;
  const api = process.env.VITE_CLUB_FASTAPI_ORIGIN;

  return {
    plugins: [react()],
    server: {
      proxy: django && api ? {
        "/manager/api": {
          target: api,
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/manager\/api(?=\/|$)/, ""),
        },
        "/manager": { target: django, changeOrigin: true },
        "/media": { target: django, changeOrigin: true },
        "/static": { target: django, changeOrigin: true },
      } : undefined,
    },
  };
});
