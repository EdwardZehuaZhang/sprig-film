// Records one scenario of the rig to an MP4: electron record.cjs <scenario> <out.mp4> <maxSeconds> [zoom] [seed]
// Runs Sprig's real page code offscreen at 1920x1080 and writes the latest
// painted frame to ffmpeg 30 times a second, so the video runs in real time.
const { app, BrowserWindow, ipcMain } = require("electron");
const path = require("path");
const fs = require("fs");
const { spawn } = require("child_process");
const [scenario, out, maxSec = "40", zoom = "1", seed = "7"] = process.argv.slice(2).filter((a) => !a.startsWith("--") && !a.endsWith("record.cjs") && a !== ".");
const W = 1920, H = 1080, FPS = 30;
const R = "/Users/edward/Github/EdwardZehuaZhang/sprig-desktop-pet";
app.commandLine.appendSwitch("autoplay-policy", "no-user-gesture-required");
ipcMain.handle("rig:model", () => { const b = fs.readFileSync(path.join(R, "assets", "sprig.glb")); return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength); });
ipcMain.on("rig:log", (_e, m) => console.log(m));
ipcMain.handle("rig:photo", () => "data:image/jpeg;base64," + fs.readFileSync(path.join(__dirname, "..", "assets", "friend-photo.jpg")).toString("base64"));
app.whenReady().then(async () => {
  const win = new BrowserWindow({ width: W, height: H, show: false, useContentSize: true,
    webPreferences: { offscreen: true, preload: path.join(__dirname, "preload.cjs"), contextIsolation: true, nodeIntegrationInSubFrames: true, webSecurity: false, backgroundThrottling: false, zoomFactor: Number(zoom) } });
  win.webContents.setAudioMuted(true);
  win.webContents.setFrameRate(FPS);
  win.webContents.on("console-message", (e) => { const m = e.message || ""; if (/error|fail/i.test(m)) console.log("console:", m); });
  let last = null;
  win.webContents.on("paint", (_e, _dirty, image) => { last = image.toBitmap(); });
  if (Number(zoom) > 1) win.webContents.on("did-finish-load", () => win.webContents.setZoomFactor(Number(zoom)));
  await win.loadFile(path.join(__dirname, "stage.html"), { query: { s: scenario, seed, big: Number(zoom) > 1 ? "1" : "" } });
  if (Number(zoom) > 1) { win.webContents.setZoomFactor(Number(zoom)); await new Promise((r) => setTimeout(r, 300)); win.webContents.executeJavaScript("window.dispatchEvent(new Event('resize'))"); }
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", `${W}x${H}`, "-r", String(FPS), "-i", "-",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "veryfast", out], { stdio: ["pipe", "inherit", "inherit"] });
  const t0 = Date.now(); let frames = 0; let doneAt = null;
  // Wait for the model to load and Sprig to appear before the clock starts.
  await new Promise((r) => setTimeout(r, 1500));
  const timer = setInterval(async () => {
    const want = Math.floor(((Date.now() - t0 - 1500) / 1000) * FPS);
    while (frames < want && last) {
      if (last.length === W * H * 4) ff.stdin.write(last);
      frames++;
    }
    const elapsed = frames / FPS;
    if (doneAt === null && frames % 15 === 0) {
      const done = await win.webContents.executeJavaScript("!!window.rigDone").catch(() => false);
      if (done) doneAt = elapsed;
    }
    if (elapsed >= Number(maxSec) || (doneAt !== null && elapsed > doneAt + 0.5)) {
      clearInterval(timer); ff.stdin.end(); ff.on("close", () => { console.log(`wrote ${out} ${elapsed.toFixed(1)} s`); app.quit(); });
    }
  }, 1000 / FPS / 2);
});
