import { spawn } from "node:child_process";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";

const ROOT = resolve(import.meta.dirname, "..");
const OUT_DIR = join(ROOT, "lookdev_check");
const CHROME_PATH = join(
  homedir(),
  ".cache",
  "hyperframes",
  "chrome",
  "chrome-headless-shell",
  "win64-158.0.8127.107",
  "chrome-headless-shell-win64",
  "chrome-headless-shell.exe"
);

const PORT_VITE = 5179;
const PORT_CDP = 9229;
const TIMES = [0.5, 1.8, 3.2];

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

async function waitForHttp(url, timeoutMs = 15000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(url);
      if (res.ok) return await res.text();
    } catch {
      // retry
    }
    await sleep(250);
  }
  throw new Error(`Timeout waiting for ${url}`);
}

class CdpClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.nextId = 1;
    this.pending = new Map();
    this.events = [];
  }
  async connect() {
    await new Promise((res, rej) => {
      this.ws.addEventListener("open", res, { once: true });
      this.ws.addEventListener("error", rej, { once: true });
    });
    this.ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(String(ev.data));
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve: res, reject: rej } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) rej(new Error(JSON.stringify(msg.error)));
        else res(msg.result);
      } else if (msg.method) {
        this.events.push(msg);
      }
    });
  }
  send(method, params = {}) {
    const id = this.nextId++;
    return new Promise((res, rej) => {
      this.pending.set(id, { resolve: res, reject: rej });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  close() {
    this.ws.close();
  }
}

async function main() {
  if (!existsSync(CHROME_PATH)) {
    throw new Error(`Headless Chrome not found at ${CHROME_PATH}`);
  }
  mkdirSync(OUT_DIR, { recursive: true });

  const viteBin = join(ROOT, "node_modules", "vite", "bin", "vite.js");
  const viteProc = spawn(process.execPath, [viteBin, "--port", String(PORT_VITE), "--host", "127.0.0.1"], {
    cwd: ROOT,
    stdio: ["ignore", "pipe", "pipe"],
  });

  const userDataDir = join(ROOT, "..", ".cache", "lookdev_chrome_profile");
  mkdirSync(userDataDir, { recursive: true });
  const chromeProc = spawn(
    CHROME_PATH,
    [
      "--headless=new",
      "--no-sandbox",
      "--disable-gpu-sandbox",
      "--enable-webgl",
      "--use-gl=angle",
      "--use-angle=swiftshader",
      "--ignore-gpu-blocklist",
      `--remote-debugging-port=${PORT_CDP}`,
      `--user-data-dir=${userDataDir}`,
      "--window-size=1080,1920",
      "about:blank",
    ],
    { stdio: ["ignore", "pipe", "pipe"] }
  );

  let client = null;
  try {
    await waitForHttp(`http://127.0.0.1:${PORT_VITE}/`);
    const targetsJson = await waitForHttp(`http://127.0.0.1:${PORT_CDP}/json/list`);
    const targets = JSON.parse(targetsJson);
    const pageTarget = targets.find((t) => t.type === "page") ?? targets[0];
    if (!pageTarget?.webSocketDebuggerUrl) {
      throw new Error("No CDP page target found");
    }

    client = new CdpClient(pageTarget.webSocketDebuggerUrl);
    await client.connect();
    await client.send("Page.enable");
    await client.send("Runtime.enable");
    await client.send("Emulation.setDeviceMetricsOverride", {
      width: 1080,
      height: 1920,
      deviceScaleFactor: 1,
      mobile: false,
    });

    await client.send("Page.navigate", { url: `http://127.0.0.1:${PORT_VITE}/` });

    // Wait for window.__STUDIO__ ready
    const deadline = Date.now() + 20000;
    let ready = false;
    while (Date.now() < deadline) {
      const evalRes = await client.send("Runtime.evaluate", {
        expression: "Boolean(window.__STUDIO__)",
        returnByValue: true,
      });
      if (evalRes?.result?.value === true) {
        ready = true;
        break;
      }
      await sleep(200);
    }
    if (!ready) throw new Error("window.__STUDIO__ did not initialize within 20s");

    for (const sec of TIMES) {
      const evalRes = await client.send("Runtime.evaluate", {
        expression: `(() => {
          window.__STUDIO__.setTime(${sec});
          return new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r({
            rects: window.__STUDIO__.getCalloutRects(),
            sfx: window.__STUDIO__.getSfxEvents()
          }))));
        })()`,
        awaitPromise: true,
        returnByValue: true,
      });

      const shot = await client.send("Page.captureScreenshot", { format: "png" });
      const outPath = join(OUT_DIR, `lookdev_${sec.toFixed(1)}s.png`);
      writeFileSync(outPath, Buffer.from(shot.data, "base64"));
      console.log(`Captured ${outPath} | callouts=${JSON.stringify(evalRes.result.value.rects)}`);
    }

    const errors = client.events.filter(
      (e) => e.method === "Runtime.exceptionThrown" || (e.method === "Runtime.consoleAPICalled" && e.params?.type === "error")
    );
    console.log(`Console/Runtime errors: ${errors.length}`);
    if (errors.length > 0) console.log(JSON.stringify(errors, null, 2));
  } finally {
    if (client) client.close();
    chromeProc.kill();
    viteProc.kill();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
