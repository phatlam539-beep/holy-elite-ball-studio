import { createReadStream, existsSync, statSync } from "node:fs";
import { extname, join, resolve } from "node:path";
import { defineConfig, type Plugin } from "vite";

const WORKSPACE_ASSETS = resolve(__dirname, "..", "assets");

const MIME: Record<string, string> = {
  ".glb": "model/gltf-binary",
  ".gltf": "model/gltf+json",
  ".mp3": "audio/mpeg",
  ".wav": "audio/wav",
  ".png": "image/png",
  ".json": "application/json",
};

function serveWorkspaceAssets(): Plugin {
  return {
    name: "serve-workspace-assets",
    configureServer(server) {
      server.middlewares.use("/assets", (req, res, next) => {
        const cleanUrl = (req.url ?? "/").split("?")[0].replace(/^\/+/, "");
        const filePath = resolve(WORKSPACE_ASSETS, cleanUrl);
        if (!filePath.startsWith(WORKSPACE_ASSETS) || !existsSync(filePath) || statSync(filePath).isDirectory()) {
          next();
          return;
        }
        const mime = MIME[extname(filePath).toLowerCase()] ?? "application/octet-stream";
        res.setHeader("Content-Type", mime);
        createReadStream(filePath).pipe(res);
      });
    },
  };
}

export default defineConfig({
  plugins: [serveWorkspaceAssets()],
  server: {
    fs: {
      allow: [resolve(__dirname, "..")],
    },
  },
});
