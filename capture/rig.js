// The director: seeds randomness, stands in for the main process's card
// windows (cards are iframes here), and plays one scenario's script.
(() => {
  const q = new URLSearchParams(location.search);
  const scenario = q.get("s") || "desk";
  // Close-up: hide the desktop clutter before anything paints.
  if (q.get("big")) document.documentElement.classList.add("big-doc");
  let seed = Number(q.get("seed") || 7);
  Math.random = () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const R = "file:///Users/edward/Github/EdwardZehuaZhang/sprig-desktop-pet";
  const fire = (name, detail) => window.dispatchEvent(new CustomEvent(name, { detail: JSON.stringify(detail ?? null) }));
  const wait = (s) => new Promise((r) => setTimeout(r, s * 1000));
  let card = null;
  const log = (m) => window.sprigHost?.log?.(`[rig] ${m}`);
  const cards = { dropped: false, closed: false, drops: 0 };

  window.addEventListener("rig-card", (e) => {
    const m = JSON.parse(e.detail);
    if (m.type === "card-open") {
      card?.remove();
      card = document.createElement("iframe");
      card.className = "card";
      card.src = `${R}/renderer/card.html?kind=${m.kind}&data=${encodeURIComponent(JSON.stringify(m.data))}`;
      card.style.left = m.x + "px"; card.style.top = m.y + "px";
      document.body.appendChild(card);
      cards.dropped = false; cards.closed = false;
    } else if (!card) return;
    else if (m.type === "card-move") { card.style.left = m.x + "px"; card.style.top = m.y + "px"; }
    else if (m.type === "card-drop") { cards.dropped = true; cards.drops++; card.contentWindow.dispatchEvent(new card.contentWindow.CustomEvent("rig-card-ready", { detail: "null" })); log("card dropped"); }
    else if (m.type === "card-close") { card.remove(); card = null; cards.closed = true; fire("rig-answer", { answer: "closed" }); }
  });
  window.addEventListener("rig-card-answer", (e) => {
    const { kind } = JSON.parse(e.detail);
    const answer = ["photo", "start", "reply"].includes(kind) ? kind : "dismiss";
    fire("rig-answer", { answer, rect: card ? { x: parseFloat(card.style.left), y: parseFloat(card.style.top) } : null });
    log("answer " + answer);
  });
  window.addEventListener("rig-card-close", () => { card?.remove(); card = null; cards.closed = true; fire("rig-answer", { answer: "closed" }); });
  let timerEnd = null;
  window.addEventListener("rig-start-timer", (e) => {
    const { minutes } = JSON.parse(e.detail);
    timerEnd = performance.now() + minutes * 60000;
    setInterval(() => { const left = Math.max(0, Math.ceil((timerEnd - performance.now()) / 1000)); document.getElementById("timer").textContent = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`; }, 250);
  });

  // The pointer: glide to an element inside the card, then click it.
  const cursor = () => document.getElementById("cursor");
  const moveTo = (x, y, dur = 0.9) => { cursor().style.transition = `transform ${dur}s cubic-bezier(.4,0,.2,1)`; cursor().style.transform = `translate(${x}px, ${y}px)`; return wait(dur + 0.05); };
  async function clickIn(selector, pick = 0) {
    const doc = card.contentDocument; const el = doc.querySelectorAll(selector)[pick];
    const r = el.getBoundingClientRect(); const cx = parseFloat(card.style.left) + r.left + r.width / 2; const cy = parseFloat(card.style.top) + r.top + r.height / 2;
    await moveTo(cx - 4, cy - 2);
    await wait(0.35);
    cursor().style.transition = "transform 0.08s"; cursor().style.transform += " scale(0.9)"; await wait(0.1);
    cursor().style.transform = `translate(${cx - 4}px, ${cy - 2}px)`;
    el.click();
    log("clicked " + selector);
  }
  const until = async (fn) => { while (!fn()) await wait(0.1); };
  // Real mouse events on the page, for picking Sprig up, and the drawn pointer moving with them.
  const mouse = (type, p) => window.dispatchEvent(new MouseEvent(type, { clientX: p.x, clientY: p.y, button: 0, buttons: type === "mouseup" ? 0 : 1, bubbles: true }));
  async function drag(a, b, secs) {
    const n = Math.max(2, Math.round(secs * 60));
    cursor().style.transition = "none";
    for (let i = 1; i <= n; i++) {
      const p = { x: a.x + ((b.x - a.x) * i) / n, y: a.y + ((b.y - a.y) * i) / n };
      cursor().style.transform = `translate(${p.x}px, ${p.y}px)`;
      mouse("mousemove", p);
      await wait(secs / n);
    }
  }

  const scripts = {
    async desk() { moveTo(1500, 900, 0.01); },
    async timer() {
      moveTo(1210, 640, 0.01);
      await wait(1.5); fire("rig-working", { app: "Pages" });
      await until(() => cards.dropped); await wait(1.2);
      await clickIn("#pick button", 0); await wait(0.6);
      await clickIn("#open");
      await until(() => cards.closed); await wait(2);
      window.rigDone = true;
    },
    async done() {
      moveTo(1240, 700, 0.01);
      await wait(1); fire("rig-timer-done", { minutes: 25 });
      await until(() => cards.dropped); await wait(2.5);
      await clickIn("#done"); await wait(1.5); window.rigDone = true;
    },
    async camera() {
      moveTo(1260, 680, 0.01);
      await wait(1); fire("rig-ask-photo");
      await until(() => cards.dropped); await wait(1.2);
      await clickIn("#open"); await wait(2.4);
      await clickIn("#shutter"); await wait(3); window.rigDone = true;
    },
    async zoomies() { moveTo(1700, 950, 0.01); },
    // Sprig looks out at her, then walks off the edge of his screen (for the goodbye shot).
    async leave() { moveTo(1700, 950, 0.01); await wait(3.0); fire("rig-ask-photo"); await wait(9); window.rigDone = true; },
    // He gets picked up and thrown, then picked up again, carried back and set down (one shot).
    async throw() {
      moveTo(1500, 900, 0.01);
      await wait(2.0);
      const grabAt = async () => {
        let at = window.sprigAt();
        await moveTo(at.x, at.y - at.h * 0.55, 0.8);
        at = window.sprigAt();
        const p = { x: at.x, y: at.y - at.h * 0.55 };
        await moveTo(p.x, p.y, 0.15);
        await wait(0.3);
        mouse("mousemove", p); mouse("mousedown", p);
        log("grab " + window.sprigAt().held);
        return p;
      };
      // 1: a throw. Lift him a little, let him dangle, then a quick fling.
      let p = await grabAt();
      const q = { x: p.x - 20, y: p.y - 70 };
      await drag(p, q, 0.7);
      await wait(0.4);
      await drag(q, { x: q.x + 170, y: q.y - 90 }, 0.13);
      mouse("mouseup", { x: q.x + 170, y: q.y - 90 });
      log("thrown");
      await wait(3.2);
      // 2: drag and drop. Pick him up, carry him slowly back across, stop, let go.
      p = await grabAt();
      const r = { x: p.x - 380, y: p.y + 40 };
      await drag(p, { x: p.x - 30, y: p.y - 50 }, 0.5);
      await drag({ x: p.x - 30, y: p.y - 50 }, r, 1.8);
      await wait(0.5);
      mouse("mouseup", r);
      log("dropped");
      await wait(3.5);
      window.rigDone = true;
    },
    async friend() {
      moveTo(1260, 680, 0.01);
      await wait(1); fire("rig-friend-photo", { from: "Mia", id: "1" });
      await until(() => cards.drops >= 1); await wait(2.6);
      await clickIn("#open");
      await until(() => cards.drops >= 2); await wait(1.2);
      await clickIn("#open"); await wait(2.4);
      await clickIn("#shutter"); await wait(3); window.rigDone = true;
    },
  };
  window.addEventListener("load", () => setTimeout(() => scripts[scenario](), 1500));
})();
