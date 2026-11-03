// Recording rig preload. In the top frame it stands in for Sprig's real
// preload (window.sprigHost); in card iframes it stands in for the card
// preload (window.card). Messages travel as DOM events on the shared window.
const { contextBridge, ipcRenderer, webFrame } = require("electron");

const isTop = window === window.top;
const on = (name, fn) => window.addEventListener(name, (e) => fn(e.detail ? JSON.parse(e.detail) : undefined));
const emit = (target, name, detail) => target.dispatchEvent(new target.CustomEvent(name, { detail: JSON.stringify(detail ?? null) }));

if (isTop) {
  contextBridge.exposeInMainWorld("sprigHost", {
    setOverPet() {},
    sendCard: (msg) => emit(window, "rig-card", msg),
    onCardAnswer: (fn) => on("rig-answer", fn),
    onAskPhoto: (fn) => on("rig-ask-photo", fn),
    onAskTimer: (fn) => on("rig-ask-timer", fn),
    onWorking: (fn) => on("rig-working", fn),
    onTimerDone: (fn) => on("rig-timer-done", fn),
    onFriendPhoto: (fn) => on("rig-friend-photo", fn),
    onSound: () => {},
    loadModel: () => ipcRenderer.invoke("rig:model"),
    character: async () => ({ id: "sprig", theme: {} }),
    card: { w: 280, h: 330 },
    debug: false,
    demo: true,
    log: (m) => ipcRenderer.send("rig:log", String(m)),
  });
} else {
  const q = new URLSearchParams(location.search);
  const top = window.top;
  contextBridge.exposeInMainWorld("card", {
    kind: q.get("kind") || "camera",
    data: JSON.parse(q.get("data") || "null"),
    demo: false,
    onReady: (fn) => on("rig-card-ready", () => fn()),
    askCamera: async () => true,
    savePhoto: async () => ({ file: "/Users/ines/Pictures/Sprig/Sprig photo.jpg", sent: true }),
    getPhoto: () => ipcRenderer.invoke("rig:photo"),
    showPhoto() {},
    startTimer: (minutes) => emit(top, "rig-start-timer", { minutes }),
    answer: (kind) => emit(top, "rig-card-answer", { kind }),
    close: () => emit(top, "rig-card-close", {}),
  });
  // The camera: no real webcam in a recording. It plays the generated webcam clip of Ines
  // (assets/gen/ines-webcam.mp4); if that can't play, a drawn stand-in feed.
  webFrame.executeJavaScript(`(() => {
    navigator.mediaDevices.getUserMedia = async () => {
      try {
        const v = document.createElement("video");
        v.src = "file:///Users/edward/Github/EdwardZehuaZhang/sprig-film/assets/gen/ines-webcam.mp4";
        v.muted = true; v.loop = true; v.playsInline = true;
        await v.play();
        return v.captureStream();
      } catch (e) {}
      const c = document.createElement("canvas"); c.width = 640; c.height = 480;
      const g = c.getContext("2d"); const img = new Image(); img.src = "../assets/frames/sprig-s.png";
      let t = 0;
      const draw = () => {
        t += 1;
        const grd = g.createLinearGradient(0, 0, 0, 480); grd.addColorStop(0, "#d9cbb8"); grd.addColorStop(1, "#b9a68f");
        g.fillStyle = grd; g.fillRect(0, 0, 640, 480);
        g.fillStyle = "rgba(60,45,35,0.35)"; g.beginPath(); g.ellipse(250, 520, 210, 260, 0, 0, Math.PI * 2); g.fill();
        if (img.complete) g.drawImage(img, 330, 170 + Math.sin(t / 12) * 4, 260, 241);
        g.fillStyle = "rgba(255,255,255,0.85)"; g.font = "600 20px sans-serif"; g.fillText("placeholder: Ines + her toy", 18, 34);
        requestAnimationFrame(draw);
      };
      draw();
      return c.captureStream(30);
    };
  })()`);
}
