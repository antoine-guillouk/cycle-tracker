import { createReadStream, existsSync } from "node:fs";
import { resolve } from "node:path";
import { svelte } from "@sveltejs/vite-plugin-svelte";
import type { Connect, Plugin } from "vite";
import { defineConfig } from "vitest/config";
import { CSP } from "./src/lib/csp";

// The encrypted data file. The app only knows the URL /data.bin, as it will when hosted.
const DATA_FILE = resolve(process.env.CYCLE_DATA_FILE ?? "../contract/fixtures/demo.bin");

const serveData: Connect.NextHandleFunction = (request, response, next) => {
  if (request.url?.split("?")[0] !== "/data.bin") return next();
  if (!existsSync(DATA_FILE)) {
    response.statusCode = 404;
    response.end();
    return;
  }
  response.setHeader("Content-Type", "application/octet-stream");
  response.setHeader("Cache-Control", "no-store");
  createReadStream(DATA_FILE).pipe(response);
};

function localData(): Plugin {
  return {
    name: "local-data-file",
    configureServer: (server) => void server.middlewares.use(serveData),
    configurePreviewServer: (server) => void server.middlewares.use(serveData),
  };
}

// Strict CSP in the built page only: it would break Vite's hot reload in dev.
function contentSecurityPolicy(): Plugin {
  return {
    name: "content-security-policy",
    apply: "build",
    transformIndexHtml: () => [
      {
        tag: "meta",
        attrs: { "http-equiv": "Content-Security-Policy", content: CSP },
        injectTo: "head-prepend",
      },
    ],
  };
}

export default defineConfig({
  plugins: [svelte(), localData(), contentSecurityPolicy()],
  build: { assetsInlineLimit: 0 },
  test: { include: ["src/**/*.test.ts"] },
});
