const { app, BrowserWindow, ipcMain } = require("electron");
const fs = require("fs"), path = require("path");
const [glb, out, clip] = process.argv.slice(2).filter(a => !a.endsWith("pose.cjs") && a !== ".");
ipcMain.handle("pose:model", () => { const b = fs.readFileSync(glb); return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength); });
app.whenReady().then(async () => {
  const win = new BrowserWindow({ width: 1200, height: 300, show: false, webPreferences: { preload: path.join(__dirname, "pre.cjs"), webSecurity: false, offscreen: true } });
  await win.loadFile(path.join(__dirname, "pose.html"), { query: { clip: clip || "pull" } });
  for (let i = 0; i < 100; i++) { if (await win.webContents.executeJavaScript("!!window.ready")) break; await new Promise(r => setTimeout(r, 100)); }
  await new Promise(r => setTimeout(r, 300));
  const shots = await win.webContents.executeJavaScript("window.shots"); shots.forEach((d, i) => fs.writeFileSync(out.replace(".png", "-" + i + ".png"), Buffer.from(d.split(",")[1], "base64"))); app.quit();
});
