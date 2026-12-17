// Renders reel.html frame by frame (Playwright + Chromium) and encodes it with FFmpeg.
//   node render.mjs                -> out/golden-erp-reps-reel.mp4 (reel.html)
//   node render.mjs --page reel-erp.html --out golden-erp-reel.mp4   -> the general ERP reel
//   (1080x1920, 30 fps, with music if out/music.wav exists)
//   node render.mjs --preview      -> a few still frames in out/preview/
//   node render.mjs --cta "..." --note "..."   -> override the call-to-action texts
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright"); // global install or `npm i -D playwright`
import { spawn } from "node:child_process";
import { mkdirSync, existsSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const opt = (k) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : undefined; };
const preview = args.includes("--preview");
const FPS = Number(opt("--fps") ?? 30);
const outDir = path.join(here, "out");
mkdirSync(outDir, { recursive: true });

const pageFile = opt("--page") ?? "reel.html";
const outName = opt("--out") ?? "golden-erp-reps-reel.mp4";
const url = new URL(pathToFileURL(path.join(here, pageFile)));
if (opt("--cta")) url.searchParams.set("cta", opt("--cta"));
if (opt("--note")) url.searchParams.set("note", opt("--note"));

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
await page.goto(url.href);
await page.evaluate(() => window.ready);
const DURATION = await page.evaluate(() => window.DURATION);

if (preview) {
  const dir = path.join(outDir, "preview"); mkdirSync(dir, { recursive: true });
  const cuts = await page.evaluate(() => window.CUTS ?? []);
  const times = opt("--at") ? opt("--at").split(",").map(Number) : [...cuts.map((c) => c - 0.4), DURATION - 0.5];
  for (const t of times) {
    await page.evaluate((t) => window.seek(t), t);
    await page.screenshot({ path: path.join(dir, `t${t.toFixed(1)}.png`) });
  }
  console.log("preview frames ->", dir);
  await browser.close(); process.exit(0);
}

const music = path.join(outDir, "music.wav");
const out = path.join(outDir, outName);
const ff = spawn("ffmpeg", [
  "-y", "-loglevel", "error",
  "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-",
  ...(existsSync(music) ? ["-i", music, "-c:a", "aac", "-b:a", "192k", "-shortest"] : []),
  "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high",
  "-movflags", "+faststart", out,
], { stdio: ["pipe", "inherit", "inherit"] });

const total = Math.round(DURATION * FPS);
for (let f = 0; f < total; f++) {
  await page.evaluate((t) => window.seek(t), f / FPS);
  const buf = await page.screenshot({ type: "jpeg", quality: 95 });
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
  if (f % 60 === 0) process.stdout.write(`\rframe ${f}/${total}`);
}
ff.stdin.end();
await new Promise((r) => ff.on("close", r));
await browser.close();
console.log(`\ndone -> ${out}`);
