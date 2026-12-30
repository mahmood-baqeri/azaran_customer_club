import { defineConfig, type ProxyOptions } from "vite";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react-swc";

const guideSource = fileURLToPath(new URL("./public/assets/Azar-Club-Rules-Points.pdf", import.meta.url));
const guidePayload = () => JSON.stringify({ pdf: readFileSync(guideSource).toString("base64") });
const guideAsset = "assets/club-guide-document.json";

// Only forward the direct connection address, never a browser-supplied forwarding chain.
const forwardPeer: ProxyOptions["configure"] = proxy => {
  proxy.on("proxyReq", (outgoing, incoming) => {
    outgoing.removeHeader("x-forwarded-for");
    if (incoming.socket.remoteAddress) {
      outgoing.setHeader("x-forwarded-for", incoming.socket.remoteAddress);
    }
  });
};

export default defineConfig(() => {
  const django = process.env.VITE_CLUB_DJANGO_ORIGIN;
  const api = process.env.VITE_CLUB_FASTAPI_ORIGIN;

  return {
    plugins: [react(), {
      name: "club-guide-document",
      configureServer(server) {
        server.middlewares.use(`/${guideAsset}`, (_request, response) => {
          response.setHeader("Content-Type", "application/json");
          response.setHeader("Cache-Control", "no-store");
          try {
            response.end(guidePayload());
          } catch {
            response.statusCode = 404;
            response.end();
          }
        });
      },
      generateBundle() {
        this.emitFile({ type: "asset", fileName: guideAsset, source: guidePayload() });
      },
    }],
    server: {
      proxy: django && api ? {
        "/manager/api": {
          target: api,
          configure: forwardPeer,
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/manager\/api(?=\/|$)/, ""),
        },
        "/manager": { target: django, configure: forwardPeer, changeOrigin: true },
        "/media": { target: django, changeOrigin: true },
        "/static": { target: django, changeOrigin: true },
      } : undefined,
    },
  };
});
