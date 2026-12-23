/* Filament: the animations, all plain canvas.
   #web    behind the page: cartoon galaxies, a cluster full of X-ray gas, a black hole with jets, a telescope and flying photons
   #xray   around the avatar: photons arriving one by one from a beta-model cluster, piling up into an image
   #spec   the spectrum bench: 40,000 simulated photons around the iron line, re-binned live
   Everything holds still for prefers-reduced-motion and pauses when it is off screen or the tab is hidden. */
(function () {
  "use strict";
  const $ = (s) => document.querySelector(s);
  const still = () => !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
  const dark = () => {
    const t = document.documentElement.dataset.theme;
    return t ? t === "dark" : !(window.matchMedia && matchMedia("(prefers-color-scheme: light)").matches);
  };
  const ctxOf = (c) => { try { return c && c.getContext ? c.getContext("2d") : null; } catch (e) { return null; } };
  const rnd = (a, b) => a + Math.random() * (b - a);
  const gauss = () => Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(6.2832 * Math.random());

  // ── the cartoon sky ──────────────────────────────────────────────────────
  // Every photon crosses the page at the same speed, because they all do. Only the wavelength differs:
  // pink is soft (long wave), yellow is medium, cyan is hard (short wave), like a three-colour X-ray image.
  const Sky = { w: 0, h: 0, t: 0, stars: [], things: [], photons: [], sat: null };
  const INK = "#1b0d35", BANDS = [{ c: "#ff5ca8", l: 27 }, { c: "#ffd447", l: 17 }, { c: "#4fd8ff", l: 10 }], C = 330;
  const sprite = (size, draw) => { const c = document.createElement("canvas"); c.width = c.height = size * 2; const g = ctxOf(c); if (g) { g.scale(2, 2); g.translate(size / 2, size / 2); g.lineCap = g.lineJoin = "round"; draw(g); } return c; };
  const disc = (g, x, y, r, fill, line) => { g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = fill; g.fill(); if (line) { g.lineWidth = line; g.strokeStyle = INK; g.stroke(); } };
  const glow = (g, r, c, a) => { const gr = g.createRadialGradient(0, 0, 0, 0, 0, r); gr.addColorStop(0, c + a); gr.addColorStop(1, c + "00"); g.fillStyle = gr; g.beginPath(); g.arc(0, 0, r, 0, 7); g.fill(); };
  function arm(g, phase, r, turns) { g.beginPath(); for (let k = 0; k <= 40; k++) { const t = k / 40, a = phase + turns * 6.2832 * t, q = r * (0.12 + 0.88 * t); g[k ? "lineTo" : "moveTo"](q * Math.cos(a), q * Math.sin(a)); } }
  const galaxyArt = (c1, c2, core) => sprite(240, (g) => {
    glow(g, 116, c1, "55");
    for (const [w, ink] of [[25, true], [15, false]]) [[0, c1], [Math.PI, c2]].forEach(([p, c]) => { arm(g, p, 90, 0.95); g.lineWidth = w; g.strokeStyle = ink ? INK : c; g.stroke(); });
    for (let i = 0; i < 16; i++) { const a = rnd(0, 6.28), r = rnd(38, 96); disc(g, r * Math.cos(a), r * Math.sin(a), rnd(1.5, 3.6), "#fff"); }
    disc(g, 0, 0, 20, core, 5); disc(g, -5, -5, 6, "#ffffffcc");
  });
  let Art = null;
  function makeArt() {
    Art = {
      spirals: [galaxyArt("#4fd8ff", "#ff8fc6", "#fff3c4"), galaxyArt("#ffd447", "#ff5ca8", "#ffffff"), galaxyArt("#6ff0c0", "#a68bff", "#ffd447")],
      gas: sprite(300, (g) => { g.save(); g.scale(1.15, 0.9); glow(g, 125, "#ff3fa0", "cc"); g.restore(); g.save(); g.translate(26, -10); glow(g, 70, "#ffb3d9", "bb"); g.restore(); g.save(); g.translate(-78, 26); glow(g, 62, "#6a5cff", "dd"); g.restore(); g.save(); g.translate(84, -34); glow(g, 58, "#6a5cff", "dd"); g.restore(); }),
      members: sprite(300, (g) => { for (const [x, y, r, k] of [[0, 0, 15, 0.8], [-44, -26, 9, 0.6], [38, 24, 10, 0.7], [-70, 30, 8, 0.6], [66, -36, 9, 0.75], [14, -52, 7, 0.6], [-18, 48, 7, 0.7], [-100, 8, 5, 0.7], [104, -10, 6, 0.6], [80, 34, 5, 0.8]]) { g.save(); g.translate(x, y); g.rotate(x); g.scale(1, k); disc(g, 0, 0, r, "#ffe9b0", 3.4); disc(g, -r * 0.25, -r * 0.25, r * 0.35, "#fff"); g.restore(); } }),
      hole: sprite(200, (g) => { g.save(); g.scale(1, 0.36); disc(g, 0, 0, 62, "#ff5ca8", 7); disc(g, 0, 0, 47, "#ffd447"); disc(g, 0, 0, 33, "#fff3c4"); g.restore(); disc(g, 0, 0, 17, "#0b0620", 4); g.beginPath(); g.arc(0, 0, 17, 0.15, 3); g.lineWidth = 8; g.strokeStyle = "#ffd447"; g.stroke(); }),
      sat: sprite(150, (g) => {
        g.lineWidth = 4; g.strokeStyle = INK;
        const box = (x, y, w, h, f, r) => { g.beginPath(); if (g.roundRect) g.roundRect(x, y, w, h, r || 3); else g.rect(x, y, w, h); g.fillStyle = f; g.fill(); g.stroke(); };
        for (const y of [-56, 24]) { box(-14, y, 28, 32, "#3f7bff"); g.lineWidth = 2; g.beginPath(); g.moveTo(0, y); g.lineTo(0, y + 32); g.moveTo(-14, y + 16); g.lineTo(14, y + 16); g.stroke(); g.lineWidth = 4; }
        box(-4, -26, 8, 52, "#d9d4ff"); box(-32, -13, 56, 26, "#ffd447", 7); box(24, -17, 16, 34, "#fff3c4", 4); box(-42, -9, 11, 18, "#ff5ca8", 3);
        disc(g, -14, -2, 3, INK); disc(g, 2, -2, 3, INK); g.beginPath(); g.arc(-6, 1, 5, 0.3, 2.84); g.lineWidth = 2.6; g.stroke();       // a pleased telescope
      }),
    };
  }
  function buildSky() {
    const c = $("#web"), g = ctxOf(c);
    if (!g) return;
    if (!Art) makeArt();
    const dpr = Math.min(1.5, window.devicePixelRatio || 1), W = (Sky.w = innerWidth), H = (Sky.h = innerHeight), wide = W > 860;
    c.width = W * dpr; c.height = H * dpr; g.setTransform(dpr, 0, 0, dpr, 0, 0);
    Sky.stars = Array.from({ length: wide ? 90 : 45 }, () => ({ x: Math.random() * W, y: Math.random() * H, r: rnd(0.6, 2.1), p: rnd(0, 6.28), c: ["#ffffff", "#ffd447", "#4fd8ff", "#ff8fc6"][(Math.random() * 4) | 0] }));
    const S = (k, x, y, s, tilt, v) => ({ kind: "spiral", art: k, x: x * W, y: y * H, s, tilt, v, a: rnd(0, 6.28) });
    Sky.things = wide
      ? [S(0, 0.035, 0.2, 0.95, -0.5, 0.10), S(1, 0.965, 0.13, 0.75, 0.6, -0.13), S(2, 0.02, 0.86, 1.05, 0.3, 0.08), S(1, 0.36, 0.955, 0.6, -0.2, 0.12), S(0, 0.55, 0.13, 0.42, 0.9, 0.16),
        { kind: "cluster", x: 0.965 * W, y: 0.56 * H, s: 0.95 }, { kind: "hole", x: 0.6 * W, y: 0.86 * H, s: 0.8, tilt: 0.5 }]
      : [S(0, 0.98, 0.17, 0.6, -0.5, 0.12), S(1, -0.02, 0.1, 0.5, 0.6, -0.14), S(2, 1.0, 0.9, 0.7, 0.3, 0.1), { kind: "cluster", x: 0.99 * W, y: 0.53 * H, s: 0.55 }];
    Sky.sat = { x: -80, y: H * rnd(0.1, 0.3), wait: 3 };
    Sky.photons = Array.from({ length: wide ? 9 : 5 }, () => emit(rnd(0, 1.5)));
    if (still()) Sky.photons.forEach((p) => { p.x = Math.random() * W; p.y = Math.random() * H; });
  }
  function emit(wait, x, y) {
    const src = Sky.things.filter((t) => t.kind !== "spiral"), from = src[(Math.random() * src.length) | 0] || { x: Sky.w, y: Sky.h };
    const a = x === undefined ? Math.atan2(rnd(0, Sky.h) - from.y, rnd(0.05, 0.95) * Sky.w - from.x) : rnd(0, 6.28), b = BANDS[(Math.random() * 3) | 0];
    return { x: x === undefined ? from.x : x, y: y === undefined ? from.y : y, a, b, wait: wait || 0, age: 0, n: rnd(3.4, 5), once: x !== undefined };
  }
  function drawPhoton(g, p, d) {
    const len = Math.min(p.b.l * p.n, p.age * C), amp = 4 + p.b.l * 0.28;
    if (len < 6) return;
    g.save(); g.translate(p.x, p.y); g.rotate(p.a);
    const path = () => { g.beginPath(); for (let u = 0; u <= len; u += 2) { const q = u / len, e = Math.sin(Math.PI * Math.min(1, 0.08 + q * 0.92)); g[u ? "lineTo" : "moveTo"](-u, Math.sin((u / p.b.l) * 6.2832 + p.age * 9) * amp * e); } };
    if (d) { path(); g.strokeStyle = p.b.c; g.globalAlpha = 0.22; g.lineWidth = 11; g.stroke(); }
    else { path(); g.strokeStyle = INK; g.globalAlpha = 0.55; g.lineWidth = 6; g.stroke(); }
    path(); g.globalAlpha = 0.95; g.strokeStyle = p.b.c; g.lineWidth = 3.4; g.stroke();
    disc(g, 2, 0, 4.6, "#fff"); g.globalAlpha = 0.4; disc(g, 2, 0, 9, p.b.c);
    g.restore();
  }
  function drawSky(dt) {
    const c = $("#web"), g = ctxOf(c), W = Sky.w, H = Sky.h;
    if (!g || !W) return;
    const d = dark(), t = (Sky.t += dt), calm = (W > 860 ? 1 : 0.75) * Math.max(0.5, 1 - Math.max(0, scrollY - H * 0.35) / (H * 0.7));      // quieter behind the lists
    g.clearRect(0, 0, W, H); g.lineCap = g.lineJoin = "round";
    for (const s of Sky.stars) { g.globalAlpha = (d ? 0.85 : 0.5) * (0.45 + 0.55 * Math.sin(t * 1.6 + s.p)) * calm; if (g.globalAlpha > 0.05) disc(g, s.x, s.y, s.r, d ? s.c : INK); }
    const put = (im, k) => { const q = (im.width / 2) * k; g.drawImage(im, -q / 2, -q / 2, q, q); };
    for (const o of Sky.things) {
      const bob = Math.sin(t * 0.7 + o.x) * 5;
      g.save(); g.globalAlpha = calm; g.translate(o.x, o.y + bob - scrollY * 0.03);
      if (o.kind === "spiral") { g.rotate(o.tilt); g.scale(1, 0.58); g.rotate(o.a + t * o.v * 2.2); put(Art.spirals[o.art], o.s); }
      else if (o.kind === "cluster") { const k = 1 + 0.06 * Math.sin(t * 1.9); g.globalAlpha = calm * 0.95; g.save(); g.scale(k, k); put(Art.gas, o.s); g.restore(); g.rotate(Math.sin(t * 0.3) * 0.12); put(Art.members, o.s); }
      else {                                                            // an active nucleus with two jets
        g.rotate(o.tilt);
        for (const s of [-1, 1]) {
          const L = 120 * o.s * (1 + 0.05 * Math.sin(t * 7));
          g.beginPath(); g.moveTo(-6 * o.s, 0); g.lineTo(-15 * o.s, s * L); g.quadraticCurveTo(0, s * (L + 16), 15 * o.s, s * L); g.lineTo(6 * o.s, 0); g.closePath(); g.fillStyle = "#4fd8ff"; g.globalAlpha = calm * 0.8; g.fill(); g.lineWidth = 4; g.strokeStyle = INK; g.stroke();
          for (let k = 0; k < 3; k++) { const u = (t * 0.9 + k / 3) % 1; g.globalAlpha = calm * (1 - u); disc(g, 0, s * u * L, (3 + 6 * u) * o.s, "#fff"); }
        }
        g.globalAlpha = calm; put(Art.hole, o.s);
      }
      g.restore();
    }
    const s = Sky.sat;
    if (s.wait > 0) s.wait -= dt; else { s.x += dt * 42; if (s.x > W + 90) { s.x = -80; s.y = H * rnd(0.08, 0.35); s.wait = rnd(5, 14); } }
    g.save(); g.globalAlpha = calm; g.translate(s.x, s.y + Math.sin(t * 1.3) * 8); g.rotate(0.12 * Math.sin(t * 0.8)); put(Art.sat, W > 860 ? 0.85 : 0.6); g.restore();
    for (let i = Sky.photons.length - 1; i >= 0; i--) {
      const p = Sky.photons[i];
      if (p.wait > 0) { p.wait -= dt; continue; }
      p.age += dt; p.x += Math.cos(p.a) * C * dt; p.y += Math.sin(p.a) * C * dt;
      const out = p.x < -160 || p.x > W + 160 || p.y < -160 || p.y > H + 160;
      if (out) { if (p.once) Sky.photons.splice(i, 1); else Sky.photons[i] = emit(rnd(0.1, 1.8)); continue; }
      g.globalAlpha = calm; drawPhoton(g, p, d);
    }
    g.globalAlpha = 1;
  }
  function spray(x, y, n) { if (still() || Sky.photons.length > 40) return; for (let i = 0; i < n; i++) Sky.photons.push(emit(0, x, y)); }

  // ── the avatar: tap for a one-liner, shades included ─────────────────────
  const QUIPS = ["Hot gas? Call me when it hits 100 million kelvin.", "Background subtracted. Drama too.", "Reduced chi-squared of 1. Obviously.", "Aim for the stars? I went for the clusters.", "My bins, my rules.",
    "Pile-up? Only in my inbox.", "Not lost. Just an infalling subcluster.", "Even my photons arrive on time.", "My favourite pick-up line? Iron, 6.7 keV.", "Dark matter: 85%. Attitude: the rest.", "Apply first. Doubt later.", "Cool core. Warm heart. Hot data."];
  let quip = -1;
  function sayNext() { const el = $("#quip"); if (!el) return; quip = quip < 0 ? new Date().getDate() % QUIPS.length : (quip + 1) % QUIPS.length; el.textContent = QUIPS[quip]; el.classList.remove("pop"); void el.offsetWidth; el.classList.add("pop"); }
  function avatar() {
    const b = $("#portrait");
    sayNext();
    if (!b) return;
    // the drawing goes inline so its shades can be dropped by a tap; without a connection the plain picture stays
    try { fetch("riya.svg").then((r) => r.text()).then((x) => { if (/^<svg /.test(x)) b.innerHTML = x; }).catch(() => {}); } catch (e) { /* the picture stays */ }
    let off;
    b.addEventListener("click", () => {
      const svg = b.querySelector("svg"), r = b.getBoundingClientRect();
      if (svg) { svg.classList.add("cool"); clearTimeout(off); off = setTimeout(() => svg.classList.remove("cool"), 2600); }
      sayNext(); spray(r.left + r.width / 2, r.top + r.height / 2, 14);
    });
  }

  // ── the X-ray image around the portrait ──────────────────────────────────
  // Surface brightness of a beta model, S ~ (1 + (r/rc)^2)^(-3 beta + 1/2), sampled by inversion.
  const N = 110, X = { img: null, n: 0, flash: [], max: 1 };
  const BETA = 0.72, RC = 0.46, P = -3 * BETA + 1.5;
  function betaRadius(rmax) {
    const top = Math.pow(1 + (rmax / RC) ** 2, P) - 1;
    return RC * Math.sqrt(Math.pow(1 + Math.random() * top, 1 / P) - 1);
  }
  function photon() {
    let x, y;
    if (Math.random() < 0.05) { x = rnd(-1, 1); y = rnd(-1, 1); }                                     // background
    else if (Math.random() < 0.055) { x = 0.60 + gauss() * 0.085; y = -0.52 + gauss() * 0.07; }       // an infalling subcluster
    else { const r = betaRadius(1.35), a = 6.2832 * Math.random(); x = r * Math.cos(a) * 1.05; y = r * Math.sin(a) * 0.95; }
    const i = ((x + 1) / 2 * N) | 0, j = ((y + 1) / 2 * N) | 0;
    if (i < 0 || j < 0 || i >= N || j >= N || Math.hypot(x, y) > 1) return null;
    X.n++;
    X.max = Math.max(X.max, ++X.img[j * N + i]);
    return [i, j];
  }
  function drawXray() {
    const c = $("#xray"), g = ctxOf(c);
    if (!g || !X.img) return;
    const s = c.width / N, d = dark(), ref = Math.max(6, X.max * 0.55);
    g.clearRect(0, 0, c.width, c.height);
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
      const v = X.img[j * N + i];
      if (!v) continue;
      const u = Math.min(1, Math.log(1 + v) / Math.log(1 + ref));
      const col = d ? (u < 0.5 ? [90 + 330 * u, 60 + 64 * u, 230 - 124 * u] : [255, 92 + 240 * (u - 0.5), 168 - 194 * (u - 0.5)]) : [120 + 130 * u, 70, 220 - 90 * u];
      g.fillStyle = `rgba(${col[0] | 0},${col[1] | 0},${col[2] | 0},${(d ? 0.16 : 0.12) + 0.8 * u})`;
      g.fillRect(i * s, j * s, s - 0.8, s - 0.8);
    }
    for (const f of X.flash) {
      g.strokeStyle = d ? `rgba(255,244,214,${f.a})` : `rgba(140,40,150,${f.a})`;
      g.lineWidth = 2; g.strokeRect(f.i * s - 2, f.j * s - 2, s + 3, s + 3);
      f.a -= 0.07;
    }
    X.flash = X.flash.filter((f) => f.a > 0);
  }
  function countText() { const el = $("#counts"); if (el) el.textContent = `${X.n.toLocaleString("en-GB")} simulated photons in this exposure`; }

  // ── the spectrum bench ───────────────────────────────────────────────────
  const LO = 6.0, HI = 7.4, TOTAL = 40000, KT = 6;
  // rest energies (keV) and relative strengths: Fe XXV w, x, y, z; Fe XXVI Ly-alpha 1, 2
  const LINES = [[6.7004, 1], [6.6823, 0.18], [6.6676, 0.2], [6.6366, 0.32], [6.9732, 0.34], [6.9520, 0.17]];
  const Sp = { base: null, det: "ccd", noise: null };
  function buildSpec() {
    const sum = LINES.reduce((a, l) => a + l[1], 0);
    Sp.base = new Float32Array(TOTAL); Sp.noise = new Float32Array(TOTAL);
    for (let i = 0; i < TOTAL; i++) {
      let e;
      if (Math.random() < 0.2) {
        let r = Math.random() * sum, k = 0;
        while ((r -= LINES[k][1]) > 0 && k < LINES.length - 1) k++;
        e = LINES[k][0] * (1 + gauss() * 160 / 299792);               // 160 km/s of gas motion
      } else {
        do { e = rnd(LO - 0.5, HI + 0.5); } while (Math.random() > Math.exp(-(e - LO + 0.5) / KT) * Math.pow((LO - 0.5) / e, 0.4) * Math.exp(-(e - LO + 0.5) * 0.45));
      }
      Sp.base[i] = e; Sp.noise[i] = gauss();
    }
  }
  const RES = { ccd: 0.150, cal: 0.005 };                             // FWHM in keV near the iron line
  const binSize = () => { const v = +($("#bin") || { value: 58 }).value / 100; return 0.002 * Math.pow(0.4 / 0.002, v); };
  function drawSpec() {
    const c = $("#spec"), g = ctxOf(c);
    if (!g || !Sp.base) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1), W = c.clientWidth || 640, H = c.clientHeight || 340;
    c.width = W * dpr; c.height = H * dpr; g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const b = binSize(), n = Math.ceil((HI - LO) / b), h = new Uint32Array(n), sig = RES[Sp.det] / 2.355;
    for (let i = 0; i < TOTAL; i++) {
      const k = Math.floor((Sp.base[i] + Sp.noise[i] * sig - LO) / b);
      if (k >= 0 && k < n && LO + (k + 1) * b <= HI + 1e-9) h[k]++;
    }
    const css = getComputedStyle(document.documentElement), ink = css.getPropertyValue("--ink-2") || "#ccc", mut = css.getPropertyValue("--muted") || "#888";
    const hot = css.getPropertyValue("--plasma") || "#d8f", cool = css.getPropertyValue("--blue") || "#8bf";
    const L = 52, R = 14, T = 26, B = 40, pw = W - L - R, ph = H - T - B;
    const last = Math.floor((HI - LO) / b + 1e-9);
    let max = 0; for (let k = 0; k < last; k++) max = Math.max(max, h[k] + Math.sqrt(h[k]));
    max = max || 1;
    const x = (e) => L + (e - LO) / (HI - LO) * pw, y = (v) => T + ph * (1 - v / (max * 1.05));
    g.clearRect(0, 0, W, H);
    g.font = "12px 'Instrument Sans', system-ui, sans-serif"; g.fillStyle = mut; g.strokeStyle = mut; g.lineWidth = 1;
    g.globalAlpha = 0.5; g.beginPath(); g.moveTo(L, T); g.lineTo(L, T + ph); g.lineTo(W - R, T + ph); g.stroke(); g.globalAlpha = 1;
    g.textAlign = "center";
    for (let e = 6; e <= 7.41; e += 0.2) { g.fillText(e.toFixed(1), x(e), T + ph + 17); }
    g.fillText("Energy (keV)", L + pw / 2, H - 5);
    g.textAlign = "right"; g.fillText(Math.round(max).toLocaleString("en-GB"), L - 7, T + 9); g.fillText("0", L - 7, T + ph + 4);
    g.save(); g.translate(13, T + ph / 2); g.rotate(-Math.PI / 2); g.textAlign = "center"; g.fillText("Counts per bin", 0, 0); g.restore();
    // guides for the two iron complexes
    g.setLineDash([3, 4]); g.textAlign = "center";
    for (const [e, name] of [[6.68, "Fe XXV"], [6.966, "Fe XXVI"]]) { g.globalAlpha = 0.45; g.beginPath(); g.moveTo(x(e), T); g.lineTo(x(e), T + ph); g.stroke(); g.globalAlpha = 1; g.fillText(name, x(e), T - 8); }
    g.setLineDash([]);
    const step = pw * b / (HI - LO);
    g.strokeStyle = hot; g.lineWidth = step < 2 ? 1 : 2; g.beginPath();
    for (let k = 0; k < last; k++) { const x0 = x(LO + k * b), v = y(h[k]); if (!k) g.moveTo(x0, v); else g.lineTo(x0, v); g.lineTo(x0 + step, v); }
    g.stroke();
    if (step > 7) {                                                   // Poisson error bars when they are readable
      g.strokeStyle = cool; g.lineWidth = 1.2;
      for (let k = 0; k < last; k++) { const xm = x(LO + (k + 0.5) * b), s = Math.sqrt(h[k]); g.beginPath(); g.moveTo(xm, y(h[k] + s)); g.lineTo(xm, y(Math.max(0, h[k] - s))); g.stroke(); }
    }
    const ev = b * 1000, r = RES[Sp.det] * 1000, name = Sp.det === "ccd" ? "EPIC" : "Resolve";
    const out = $("#binout"); if (out) out.textContent = (ev < 10 ? ev.toFixed(1) : Math.round(ev)) + " eV";
    const vd = $("#verdict");
    if (vd) {
      const q = ev / r;
      vd.textContent = q > 1.2 ? `Too coarse for ${name}. The bins are wider than the detector's own resolution, so they blur detail it really measured.`
        : q > 0.6 ? `On the edge. With fewer than two bins per resolution element, ${name} loses some of the line shape.`
        : q >= 0.12 ? `A sensible choice for ${name}: a few bins across each resolution element, so nothing real is lost.`
        : `Finer than ${name} can see. Extra bins add noise per bin, not detail, so group them before fitting.`;
      vd.dataset.state = q > 1.2 ? "bad" : q > 0.6 ? "edge" : q >= 0.12 ? "good" : "fine";
    }
  }

  // ── a burst of photons when something is saved ───────────────────────────
  function burst() {
    const c = $("#burst"), g = ctxOf(c);
    if (!g || still()) return;
    const W = (c.width = innerWidth), H = (c.height = innerHeight), cols = ["#4fd8ff", "#ffd447", "#6ff0c0", "#ff5ca8", "#a68bff"];
    const bits = Array.from({ length: 70 }, () => { const a = Math.random() * 6.28, v = rnd(3, 12); return { x: W / 2, y: H * 0.4, vx: Math.cos(a) * v, vy: Math.sin(a) * v, c: cols[(Math.random() * 5) | 0], s: rnd(3, 7) }; });
    let t = 0;
    (function step() {
      g.clearRect(0, 0, W, H);
      g.globalAlpha = Math.max(0, 1 - t / 48);
      for (const b of bits) { b.x += b.vx; b.y += b.vy; b.vx *= 0.97; b.vy *= 0.97; g.fillStyle = b.c; g.fillRect(b.x, b.y, b.s, b.s); }
      if (++t < 50) requestAnimationFrame(step); else g.clearRect(0, 0, W, H);
    })();
  }

  // ── run ──────────────────────────────────────────────────────────────────
  let lastT = 0, frame = 0;
  function loop(t) {
    requestAnimationFrame(loop);
    if (document.hidden || t - lastT < 32) return;                    // about 30 frames a second
    const dt = Math.min(0.08, (t - lastT) / 1000); lastT = t; frame++;
    drawSky(dt);
    if (X.n < 60000 && scrollY < innerHeight * 1.4) {
      const k = X.n < 9000 ? 90 : 12;
      for (let i = 0; i < k; i++) { const p = photon(); if (p && i < 2) X.flash.push({ i: p[0], j: p[1], a: 0.9 }); }
      if (frame % 2 === 0) drawXray();
      if (frame % 15 === 0) countText();
    }
  }
  function init() {
    X.img = new Uint32Array(N * N);
    for (let i = 0; i < (still() ? 26000 : 2500); i++) photon();
    buildSpec(); avatar(); buildSky(); drawSky(still() ? 0.4 : 0); drawXray(); countText(); drawSpec();
    const redraw = () => { drawSky(0); drawXray(); drawSpec(); };
    if ($("#bin")) $("#bin").addEventListener("input", drawSpec);
    document.querySelectorAll("[data-det]").forEach((b) => b.addEventListener("click", () => {
      Sp.det = b.dataset.det;
      document.querySelectorAll("[data-det]").forEach((o) => o.setAttribute("aria-pressed", String(o === b)));
      drawSpec();
    }));
    const hero = $(".hero");
    if (hero) hero.addEventListener("pointerdown", (e) => { if (!e.target.closest("button, a")) spray(e.clientX, e.clientY, 7); });      // tap the sky, get photons
    let rz; addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { if (Math.abs(innerWidth - Sky.w) > 40 || innerHeight - Sky.h > 120) buildSky(); redraw(); }, 200); });
    if (typeof MutationObserver !== "undefined") new MutationObserver(redraw).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(drawSpec);
    if (!still() && ctxOf($("#web"))) requestAnimationFrame(loop);
  }
  window.Sky = { burst, drawSpec, state: { X, Sp, Sky } };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
