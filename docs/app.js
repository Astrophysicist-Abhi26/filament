/* Filament: Riya's openings and events. Plain JavaScript, no framework, no build step.
   Data: jobs.json, written every morning by scraper/scrape.py. Ranking: score.js (shared with the tests).
   Everything personal (tracker, hidden items, tuning) stays in this browser's localStorage. */
(function () {
  "use strict";

  // ── helpers ──────────────────────────────────────────────────────────────
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ESC[c]);
  const href = (u) => (/^https?:\/\//i.test(u || "") ? esc(u) : "#");
  const copy = (o) => JSON.parse(JSON.stringify(o));
  const store = {
    get(k, d) { try { const v = localStorage.getItem("fl." + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem("fl." + k, JSON.stringify(v)); } catch (e) { /* private mode */ } },
    del(k) { try { localStorage.removeItem("fl." + k); } catch (e) { /* ignore */ } },
  };
  const DAY = 86400000, pad = (n) => String(n).padStart(2, "0");
  const midnight = () => { const d = new Date(); d.setHours(0, 0, 0, 0); return d; };
  const isoOf = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  function date(s) { if (!s) return null; const [y, m, d] = String(s).slice(0, 10).split("-").map(Number); return y ? new Date(y, (m || 1) - 1, d || 1) : null; }
  const daysUntil = (s) => { const d = date(s); return d ? Math.round((d - midnight()) / DAY) : null; };
  const fmt = (s, o) => { const d = date(s); return d ? d.toLocaleDateString("en-GB", o || { day: "numeric", month: "short", year: "numeric" }) : ""; };
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  const left = (d) => (d === 0 ? "today" : d === 1 ? "tomorrow" : `${d} days left`);
  function ago(s) { const n = -daysUntil(s); return n <= 0 ? "today" : n === 1 ? "yesterday" : n < 45 ? `${n} days ago` : `${Math.round(n / 30)} months ago`; }
  const flag = (cc) => (/^[A-Z]{2}$/.test(cc || "") ? String.fromCodePoint(...[...cc].map((c) => 0x1f1e6 + c.charCodeAt(0) - 65)) : "");
  const signed = (p) => (p > 0 ? "+" : p < 0 ? "−" : "") + Math.abs(Math.round(p));
  const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
  function download(name, text, type) {
    if (window.AndroidBridge && window.AndroidBridge.saveFile) { window.AndroidBridge.saveFile(name, type, text); return; }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
  const celebrate = () => { if (window.Sky) window.Sky.burst(); };

  // ── state ────────────────────────────────────────────────────────────────
  const ARR = ["kind", "sector", "work", "region", "field", "sub"], BOOL = ["now", "short", "novisa", "nosenior", "fresh", "hidden"];
  const BLANK = { kind: [], sector: [], work: [], region: [], field: [], sub: [], country: "", deadline: "any", min: 0, now: false, short: false, novisa: false, nosenior: false, fresh: false, hidden: false };
  const S = { data: null, jobs: [], events: [], byId: new Map(), ctx: null, profiles: {}, pid: null, prof: null, f: copy(BLANK), q: "", sort: "match", tab: "postdocs", shown: 30,
    tracker: store.get("tracker", {}), hidden: new Set(store.get("hidden", [])), prev: store.get("lastVisit", null), open: new Set(), term: 0, place: 0, preset: null,
    ef: { type: "all", where: "all", mine: false, abs: false }, eq: "", esort: "date" };
  const AI = (j) => j.sector === "ai" || (j.topics || []).some((t) => t.startsWith("ml.") && t !== "ml.software" && t !== "ml.stats");
  const TABS = {
    postdocs: { head: "Postdocs and fellowships", sub: "Most of these need the PhD in hand by the start date, so they are for the year you graduate, or for seeing now what groups ask for.", test: (j) => ["postdoc", "fellowship", "scientist", "other"].includes(j.kind) && j.sector !== "ai" },
    visits: { head: "Visits, internships and project posts", sub: "Stays of a few weeks to a year, and project posts. Everything marked “Open during the PhD” can be taken up without finishing first.", test: (j) => ["visit", "project"].includes(j.kind) && j.sector !== "ai" },
    ai: { head: "AI and machine learning", sub: "Machine learning for astronomy, AI-lab research programmes and AI-for-science fellowships.", test: AI },
  };
  const LIST = new Set(Object.keys(TABS));

  function readURL() {
    const u = new URLSearchParams(location.search);
    S.pid = u.get("p"); S.q = u.get("q") || ""; S.sort = u.get("sort") || "match"; S.tab = u.get("tab") || "postdocs";
    for (const k of ARR) S.f[k] = (u.get(k) || "").split(",").filter(Boolean);
    for (const k of BOOL) S.f[k] = u.get(k) === "1";
    S.f.country = u.get("country") || ""; S.f.deadline = u.get("deadline") || "any"; S.f.min = +u.get("min") || 0;
  }
  function writeURL() {
    const u = new URLSearchParams();
    if (S.data && S.pid !== S.data.profiles.default) u.set("p", S.pid);
    if (S.tab !== "postdocs") u.set("tab", S.tab);
    if (S.q) u.set("q", S.q);
    if (S.sort !== "match") u.set("sort", S.sort);
    for (const k of ARR) if (S.f[k].length) u.set(k, S.f[k].join(","));
    for (const k of BOOL) if (S.f[k]) u.set(k, "1");
    if (S.f.country) u.set("country", S.f.country);
    if (S.f.deadline !== "any") u.set("deadline", S.f.deadline);
    if (S.f.min) u.set("min", S.f.min);
    const qs = u.toString();
    try { history.replaceState(null, "", location.pathname + (qs ? "?" + qs : "")); } catch (e) { /* file:// */ }
  }

  // ── ranking ──────────────────────────────────────────────────────────────
  function tuned(id) {
    const p = copy(S.profiles[id]), t = store.get("tune." + id, null);
    if (!t) return p;
    for (const [path, v] of Object.entries(t.set || {})) { const [a, b] = path.split("."); if (b) { p[a] = p[a] || {}; p[a][b] = v; } else p[a] = v; }
    for (const [field, x] of Object.entries(t.scale || {})) for (const n of Object.keys(p.interests)) if (n.split(".")[0] === field && p.interests[n] > 0) p.interests[n] *= x;
    return p;
  }
  function rescore() {
    S.prof = tuned(S.pid);
    for (const j of [...S.jobs, ...S.events]) { const r = LHScore.scoreJob(j, S.prof, S.ctx); j._s = r.score; j._r = r.reasons; }
  }

  // ── filtering ────────────────────────────────────────────────────────────
  const L = () => S.data.labels;
  const topicLabel = (t) => (S.data.taxonomy.subfields[t] || {}).label || t;
  const isNew = (j) => !!(S.prev && j.first_seen && j.first_seen > S.prev.slice(0, 10));
  const open = (j) => { const d = daysUntil(j.deadline); return d === null || d >= 0; };
  const hay = (j) => j._h || (j._h = [j.title, j.org, j.location, j.summary, j.speaker, L().countries[j.country], L().kinds[j.kind], ...(j.topics || []).map(topicLabel)].join(" ").toLowerCase());
  const matches = (j, q) => q.toLowerCase().split(/\s+/).filter(Boolean).every((w) => hay(j).includes(w));
  function passes(j, skip, f = S.f, q = S.q, tab = S.tab) {
    if (LIST.has(tab) && !TABS[tab].test(j)) return false;
    if (!f.hidden && S.hidden.has(j.id)) return false;
    if (!open(j)) return false;
    for (const k of ["kind", "sector", "work", "region"]) if (skip !== k && f[k].length && !f[k].includes(j[k])) return false;
    if (skip !== "country" && f.country && j.country !== f.country) return false;
    const T = j.topics || [];
    if (skip !== "field" && f.field.length && !T.some((t) => f.field.includes(t.split(".")[0]))) return false;
    if (skip !== "sub" && f.sub.length && !T.some((t) => f.sub.includes(t))) return false;
    if (f.now && !j.now) return false;
    if (f.short && !(j.months && j.months[0] <= 12)) return false;
    if (f.novisa && j.visa === "no-sponsorship") return false;
    if (f.nosenior && j.level === "senior") return false;
    if (f.fresh && !isNew(j)) return false;
    const d = daysUntil(j.deadline);
    if (f.deadline === "has" && d === null) return false;
    if (/^\d+$/.test(f.deadline) && !(d !== null && d <= +f.deadline)) return false;
    if (f.min && j._s < f.min) return false;
    return !q || matches(j, q);
  }
  const byDeadline = (a, b) => String(a.deadline || "9999").localeCompare(String(b.deadline || "9999"));
  const SORTS = {
    match: (a, b) => b._s - a._s || byDeadline(a, b) || a.title.localeCompare(b.title), deadline: (a, b) => byDeadline(a, b) || b._s - a._s,
    newest: (a, b) => String(b.posted || b.first_seen || "").localeCompare(String(a.posted || a.first_seen || "")) || b._s - a._s,
    org: (a, b) => String(a.org || "~").localeCompare(String(b.org || "~")) || b._s - a._s,
  };
  function counts(skip, vals) { const c = {}; for (const j of S.jobs) if (passes(j, skip)) for (const v of vals(j)) c[v] = (c[v] || 0) + 1; return c; }
  const countIn = (tab, f) => S.jobs.filter((j) => passes(j, null, { ...copy(BLANK), ...f }, "", tab)).length;

  // ── header and hero ─────────────────────────────────────────────────────
  function applyTheme(m) {
    if (m === "light" || m === "dark") document.documentElement.dataset.theme = m; else delete document.documentElement.dataset.theme;
    $("#theme-btn").title = "Theme: " + (m === "light" || m === "dark" ? m : "automatic");
  }
  const first = () => (S.data.site || {}).first_name || "Riya";
  const progs = (k) => (S.data.programmes || []).filter((p) => p.kind === k);
  const nextWindow = (p) => (p.windows || []).filter((w) => daysUntil(w.deadline) >= 0).sort((a, b) => a.deadline.localeCompare(b.deadline))[0];
  const PRESETS = [
    { id: "clusters", label: "Clusters and X-ray postdocs", tab: "postdocs", f: { field: ["clusters", "xray"] } },
    { id: "now", label: "Open during the PhD", tab: "visits", f: { now: true } },
    { id: "eu", label: "Postdocs in Europe", tab: "postdocs", f: { region: ["europe"] } },
    { id: "in", label: "Postdocs in India", tab: "postdocs", f: { region: ["india"] } },
    { id: "soon", label: "Closing in 2 weeks", tab: "postdocs", f: { deadline: "14" } },
    { id: "ai", label: "ML for astronomy", tab: "ai", f: { sub: ["ml.astro"] } },
    { id: "new", label: "New since last visit", tab: "postdocs", f: { fresh: true } },
  ];
  function renderHeader() {
    const d = S.data, sel = $("#profile");
    sel.innerHTML = d.profiles.list.map((p) => `<option value="${esc(p.id)}">${esc(p.label)}</option>`).join("");
    sel.value = S.pid;
    sel.title = S.profiles[S.pid].blurb || "";
    const h = new Date().getHours();
    $("#hello").textContent = `${h < 5 ? "Observing late" : h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening"}, ${first()}${h < 5 ? "?" : "!"}`;
    const pd = countIn("postdocs", {}), cl = countIn("postdocs", { field: ["clusters", "xray"] }), vi = countIn("visits", { now: true }), pv = progs("visit").length;
    const ev = S.events.filter((e) => e.kind !== "talk").length, abs = S.events.filter((e) => daysUntil(e.deadline) >= 0 && e.deadline).length, fresh = [...S.jobs, ...S.events].filter(isNew).length;
    $("#today").textContent = `${pd} postdocs and fellowships are open, ${cl} of them in clusters, X\u2011ray or high\u2011energy work. ` +
      `${vi ? plural(vi, "live visit or project post") + " and " : ""}${plural(pv, "visiting programme")} fit around a PhD, and ${plural(ev, "meeting")} ${ev === 1 ? "is" : "are"} coming up` +
      `${abs ? `, ${abs} with a deadline still ahead` : ""}.` + (fresh ? ` ${fresh} ${fresh === 1 ? "is" : "are"} new since your last visit.` : "");
    $("#discs").innerHTML = PRESETS.map((p) => [p, countIn(p.tab, p.f)]).filter(([, n]) => n).map(([p, n]) => `<button class="disc" data-preset="${p.id}" aria-pressed="${S.preset === p.id}">${esc(p.label)} <small>${n}</small></button>`).join("");
    const gen = d.generated ? new Date(d.generated) : null, ok = (d.health || []).filter((x) => x.status === "ok" || x.status === "low").length;
    $("#status").innerHTML = d.sample ? '<span class="banner">Sample data for testing.</span>' : d.snapshot
      ? `<span class="banner">First snapshot, read on ${esc(fmt(d.snapshot))}.</span> The full list arrives with the first morning run.`
      : `Updated ${esc(gen ? gen.toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "recently")}. ${ok} of ${(d.health || []).length} sources answered.` +
        (gen && Date.now() - gen > 2.5 * DAY ? ' <span class="banner">This is more than two days old. Check the Actions tab on GitHub.</span>' : "");
    if (d.site && d.site.portrait === "") $("#portrait").hidden = true;
    const repo = (d.site || {}).repo;
    if (repo) {
      const gh = "https://github.com/" + repo, inApp = /FilamentApp/.test(navigator.userAgent || "");
      $("#repo-link").href = gh;
      $("#addpos-link").href = $("#addpos-foot").href = gh + "/issues/new?template=add-position.yml";
      $("#appbtn").href = $("#app-link").href = gh + "/releases/latest/download/Filament.apk";
      const ua = navigator.userAgent || "", ios = /iPhone|iPad|iPod/.test(ua) || (/Mac/.test(ua) && navigator.maxTouchPoints > 1);
      const installed = inApp || navigator.standalone === true || (window.matchMedia && matchMedia("(display-mode: standalone)").matches);
      $("#appbtn").hidden = installed || (!ios && !!d.snapshot);
      $("#app-link").hidden = installed || ios || !!d.snapshot; $("#ios-link").hidden = installed;
      if (ios) { $("#appbtn").textContent = "Get the app"; $("#appbtn").href = "#"; $("#appbtn").onclick = (e) => { e.preventDefault(); iosHelp(); }; }
      $("#ios-link").onclick = iosHelp;
    }
    renderNext();
  }
  function iosHelp() {
    const d = $("#ios"), shut = () => (d.close ? d.close() : d.removeAttribute("open"));
    $("#ios-close").onclick = shut; d.onclick = (e) => { if (e.target === d) shut(); };       // a tap outside closes it too
    if (d.showModal) d.showModal(); else d.setAttribute("open", "");
  }
  function renderNext() {
    const items = [
      ...S.jobs.filter((j) => j.deadline && open(j) && !S.hidden.has(j.id) && (j.now || !["visit", "project"].includes(j.kind))).map((j) => ({ t: j.title, u: j.url, d: j.deadline, s: j._s, w: `${L().kinds[j.kind]}${j.org ? ", " + j.org : ""}` })),
      ...S.events.filter((e) => e.deadline && open(e)).map((e) => ({ t: e.title, u: e.url, d: e.deadline, s: e._s + 3, w: `${e.deadline_label || "Deadline"}, ${fmt(e.start, { day: "numeric", month: "short" })}` })),
      ...(S.data.programmes || []).map((p) => [p, nextWindow(p)]).filter(([p, w]) => w && !(p.id === "icts-ai" || p.id === "iucaa-pd" || p.id === "issi" || p.id === "iau-travel")).map(([p, w]) => ({ t: p.name, u: p.url, d: w.deadline, s: 92, w: p.length || p.funder })),
    ].filter((x) => daysUntil(x.d) <= 45);
    const top = items.sort((a, b) => b.s - a.s).slice(0, 8).sort((a, b) => a.d.localeCompare(b.d));
    $("#next").innerHTML = top.map((x) => { const n = daysUntil(x.d); return `<a class="due-card${n <= 7 ? " hot" : ""}" href="${href(x.u)}" target="_blank" rel="noopener"><span class="n">${n}<small>${n === 1 ? "day" : "days"}</small></span><b>${esc(x.t)}</b><span class="what">${esc(x.w)}</span></a>`; }).join("");
    $(".next").hidden = !top.length;
  }

  // ── filters panel ───────────────────────────────────────────────────────
  function options(key, labels, c) {
    return Object.keys(labels).filter((k) => c[k] || S.f[key].includes(k)).map((k) => `<label class="opt"><input type="checkbox" data-f="${key}" value="${esc(k)}"${S.f[key].includes(k) ? " checked" : ""}><span>${esc(labels[k])}</span><small>${c[k] || 0}</small></label>`).join("") || '<p class="muted">None</p>';
  }
  const toggle = (k, t) => `<label class="opt"><input type="checkbox" data-f="${k}"${S.f[k] ? " checked" : ""}><span>${t}</span></label>`;
  function renderFilters() {
    const tax = S.data.taxonomy, cF = counts("field", (j) => [...new Set((j.topics || []).map((t) => t.split(".")[0]))]), cS = counts("sub", (j) => j.topics || []), cC = counts("country", (j) => (j.country ? [j.country] : []));
    const fields = Object.keys(tax.fields).filter((f) => cF[f] || S.f.field.includes(f)).map((f) => {
      const subs = Object.keys(tax.subfields).filter((s) => tax.subfields[s].field === f && (cS[s] || S.f.sub.includes(s)));
      return `<details class="fld" data-field="${f}"${S.open.has(f) || subs.some((s) => S.f.sub.includes(s)) ? " open" : ""}><summary><label class="opt"><input type="checkbox" data-f="field" value="${f}"${S.f.field.includes(f) ? " checked" : ""}><span>${esc(tax.fields[f])}</span><small>${cF[f] || 0}</small></label></summary>` +
        subs.map((s) => `<label class="opt sub"><input type="checkbox" data-f="sub" value="${s}"${S.f.sub.includes(s) ? " checked" : ""}><span>${esc(tax.subfields[s].label)}</span><small>${cS[s] || 0}</small></label>`).join("") + "</details>";
    }).join("");
    const cc = Object.keys(cC).sort((a, b) => cC[b] - cC[a]);
    if (S.f.country && !cc.includes(S.f.country)) cc.unshift(S.f.country);
    $("#filters").innerHTML = `<div class="fhead"><b>Filters</b><button class="link" data-act="reset">Reset all</button></div>
      <fieldset><legend>Quick picks</legend>${toggle("now", "Open during the PhD")}${toggle("short", "A year or shorter")}${toggle("novisa", "Hide posts that refuse visa sponsorship")}${toggle("nosenior", "Hide senior posts")}${toggle("fresh", "New since my last visit")}</fieldset>
      <fieldset><legend>Field</legend>${fields || '<p class="muted">None</p>'}</fieldset>
      <fieldset><legend>Region</legend>${options("region", L().regions, counts("region", (j) => [j.region]))}
        <select data-f="country" aria-label="Country"><option value="">All countries</option>${cc.map((c) => `<option value="${c}"${S.f.country === c ? " selected" : ""}>${flag(c)} ${esc(L().countries[c] || c)} (${cC[c] || 0})</option>`).join("")}</select></fieldset>
      <fieldset><legend>Type</legend>${options("kind", L().kinds, counts("kind", (j) => [j.kind]))}</fieldset>
      <fieldset><legend>Kind of work</legend>${options("work", L().works, counts("work", (j) => [j.work]))}</fieldset>
      <fieldset><legend>Where</legend>${options("sector", L().sectors, counts("sector", (j) => [j.sector]))}</fieldset>
      <fieldset><legend>Deadline</legend>${[["any", "Any"], ["14", "Within 2 weeks"], ["30", "Within a month"], ["60", "Within 2 months"], ["has", "Has a deadline"]].map(([v, t]) => `<label class="opt"><input type="radio" name="deadline" data-f="deadline" value="${v}"${S.f.deadline === v ? " checked" : ""}><span>${t}</span></label>`).join("")}</fieldset>
      <fieldset><legend>Minimum match <output id="minout">${S.f.min}</output></legend><input type="range" min="0" max="90" step="5" data-f="min" value="${S.f.min}" aria-label="Minimum match"></fieldset>
      ${toggle("hidden", `Show what I hid (${S.hidden.size})`)}`;
  }

  // ── cards ───────────────────────────────────────────────────────────────
  const place = (j) => [flag(j.country), j.location || L().countries[j.country] || ""].filter(Boolean).join(" ");
  const chips = (j) => (j.topics || []).slice(0, 4).map((t) => `<button class="topic" data-sub="${esc(t)}" title="Show only this topic">${esc(topicLabel(t))}</button>`).join("");
  const reasons = (j) => ((j._r || []).length ? `<details class="why"><summary>Why ${j._s}?</summary><ul>${j._r.map((r, i) => `<li>${esc(r[0])} <span>${i ? signed(r[1]) : Math.round(r[1])}</span></li>`).join("")}</ul></details>` : "");
  const ring = (j) => `<div class="score${j._s >= 78 ? " hi" : ""}" style="--s:${j._s}" title="Match for this ranking">${j._s}</div>`;
  function length(m) { if (!m) return ""; const [a, b] = m, y = (n) => (n % 12 === 0 && n >= 24 ? `${n / 12} years` : n === 1 ? "1 month" : `${n} months`); return a === b ? y(a) : `${a} to ${y(b)}`; }
  function card(j) {
    const t = S.tracker[j.id], d = daysUntil(j.deadline), B = [`<span class="b">${esc(L().kinds[j.kind] || j.kind)}</span>`];
    if (j.now) B.push('<span class="b go">Open during the PhD</span>');
    if (j.months) B.push(`<span class="b">${esc(length(j.months))}</span>`);
    if (j.juniors) B.push('<span class="b warn">Often for BSc/MSc students, check</span>');
    if (j.sector === "ai" || j.sector === "industry") B.push(`<span class="b">${esc(L().sectors[j.sector])}</span>`);
    if (j.work && j.work !== "unknown") B.push(`<span class="b">${esc(L().works[j.work])}</span>`);
    if (j.visa === "sponsors") B.push('<span class="b go">Mentions visa support</span>');
    if (j.visa === "no-sponsorship") B.push('<span class="b bad">No visa sponsorship</span>');
    if (j.level === "senior") B.push('<span class="b warn">Senior</span>');
    if (isNew(j)) B.push('<span class="b new">New</span>');
    if (j.carried) B.push('<span class="b warn">Source down today, last known</span>');
    const dl = j.deadline ? `<span class="dl ${d <= 7 ? "urgent" : d <= 21 ? "soon" : ""}">Closes ${esc(fmt(j.deadline))}, ${left(d)}</span>` : '<span class="dl none">No deadline given</span>';
    return `<article class="job${S.hidden.has(j.id) ? " dim" : ""}" data-id="${esc(j.id)}">${ring(j)}
      <div><h3><a href="${href(j.url)}" target="_blank" rel="noopener">${esc(j.title)}</a></h3>
        <p class="meta">${j.org ? `<span class="org">${esc(j.org)}</span>` : ""}${place(j) ? `<span>${esc(place(j))}</span>` : ""}</p>
        <p class="badges">${B.join("")}${chips(j)}</p>
        ${j.summary && j.summary.length > 30 ? `<p class="summary">${esc(j.summary)}</p>` : ""}
        <p class="dates">${dl}${j.posted ? `<span>Posted ${esc(ago(j.posted))}</span>` : ""}<span>via ${esc((j.sources || []).join(", "))}</span></p>${reasons(j)}</div>
      <div class="actions"><a class="btn" href="${href(j.apply || j.url)}" target="_blank" rel="noopener">Open advert</a>
        <button class="btn ghost${t ? " on" : ""}" data-act="track">${t ? "★ " + esc(status(t.status)) : "☆ Track"}</button>
        <button class="btn ghost" data-act="hide">${S.hidden.has(j.id) ? "Unhide" : "Hide"}</button></div></article>`;
  }
  function renderList() {
    const T = TABS[S.tab], all = S.jobs.filter((j) => T.test(j) && open(j)).length, list = S.jobs.filter((j) => passes(j)).sort(SORTS[S.sort] || SORTS.match);
    $("#listhead").textContent = T.head; $("#listsub").innerHTML = esc(T.sub) + (S.tab === "postdocs" ? ' The big <a href="https://aas.org/jobregister" target="_blank" rel="noopener">AAS Job Register</a> does not allow automatic reading, so open it yourself once a week.' : "");
    $("#count").textContent = `${list.length === all ? plural(all, "opening") : `${list.length} of ${plural(all, "opening")}`}${S.q ? ` matching “${S.q}”` : ""}`;
    $("#list").innerHTML = list.length ? list.slice(0, S.shown).map(card).join("") : `<p class="empty">${all ? "Nothing matches. Remove a filter or shorten the search." : "Nothing live here today. Filament looks again tomorrow morning."}</p>`;
    $("#more").hidden = list.length <= S.shown; $("#more").textContent = `Show more (${list.length - S.shown})`;
    const ex = S.tab === "visits" ? ["Visiting programmes to apply to directly", "These rarely appear on job boards.", progs("visit")] : S.tab === "ai" ? ["AI programmes and schools", "Standing programmes, plus the AI schools and meetings in the Events tab.", progs("ai")] : null;
    $("#extra").innerHTML = ex ? `<h2>${ex[0]}</h2><p class="muted">${ex[1]}</p><div class="fgrid">${ex[2].map(prog).join("")}</div>` +
      (S.tab === "ai" ? S.events.filter((e) => (e.topics || []).some((t) => t === "ml.astro" || t === "ml.general") && e.kind !== "talk").map(eventCard).join("") : "") : "";
  }
  function update() { S.shown = 30; writeURL(); renderFilters(); renderList(); $$("#discs .disc").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.preset === S.preset))); }

  // ── events ──────────────────────────────────────────────────────────────
  function span(e) {
    const a = date(e.start), b = date(e.end || e.start), M = (d) => d.toLocaleDateString("en-GB", { month: "short" });
    if (+a === +b) return `${a.getDate()}<small>${M(a)} ${a.getFullYear()}</small>`;
    return a.getMonth() === b.getMonth() && a.getFullYear() === b.getFullYear() ? `${a.getDate()}–${b.getDate()}<small>${M(a)} ${a.getFullYear()}</small>` : `${a.getDate()}<small>${M(a)} to ${b.getDate()} ${M(b)}</small>`;
  }
  function eventCard(e) {
    const t = S.tracker[e.id], d = daysUntil(e.deadline), B = [`<span class="b">${esc(L().kinds[e.kind] || e.kind)}</span>`];
    if (e.online) B.push('<span class="b go">Online</span>');
    if (isNew(e)) B.push('<span class="b new">New</span>');
    const lab = e.deadline_label || "Deadline";
    const dl = e.deadline ? (d >= 0 ? `<span class="dl ${d <= 7 ? "urgent" : d <= 21 ? "soon" : ""}">${esc(lab)}: ${esc(fmt(e.deadline))}, ${left(d)}</span>` : `<span class="dl past">${esc(lab)} passed on ${esc(fmt(e.deadline))}</span>`) : '<span class="dl none">Check the page for deadlines</span>';
    return `<article class="event${e.pinned ? " pick" : ""}" data-id="${esc(e.id)}"><div class="day">${span(e)}</div>
      <div><h3><a href="${href(e.url)}" target="_blank" rel="noopener">${esc(e.title)}</a></h3>
        <p class="meta">${place(e) ? `<span>${esc(place(e))}</span>` : ""}<span>match ${e._s}</span></p><p class="badges">${B.join("")}${chips(e)}</p>
        ${e.why ? `<p class="why-line">${esc(e.why)}</p>` : e.summary && e.summary.length > 90 && !/^Meeting Dates/.test(e.summary) ? `<p class="summary">${esc(e.summary)}</p>` : ""}
        <p class="dates">${dl}<span>${e.checked ? `dates checked ${esc(fmt(e.checked))}` : `via ${esc((e.sources || []).join(", "))}`}</span></p>${reasons(e)}</div>
      <div class="actions"><button class="btn ghost${t ? " on" : ""}" data-act="track">${t ? "★ Tracked" : "☆ Track"}</button></div></article>`;
  }
  const HER = (e) => (e.topics || []).some((t) => /^(clusters|xray)\./.test(t));
  function eventList(f = S.ef) {
    return S.events.filter((e) => (e.end || e.start) >= isoOf(midnight()) && !S.hidden.has(e.id) &&
      (f.type === "all" ? e.kind !== "talk" : e.kind === f.type) && (f.where === "all" || (f.where === "remote" ? e.online || e.region === "remote" : e.region === f.where)) &&
      (!f.mine || HER(e)) && (!f.abs || (e.deadline && open(e))) && (!S.eq || matches(e, S.eq)));
  }
  function renderEvents() {
    const f = S.ef, n = (o) => eventList({ ...f, ...o }).length, btn = (k, v, t) => { const c = n({ [k]: v }); return c || f[k] === v ? `<button data-ek="${k}" data-ev="${v}" aria-pressed="${f[k] === v}">${t} <small>${c}</small></button>` : ""; };
    $("#echips").innerHTML = btn("type", "all", "All meetings") + ["conference", "workshop", "school", "programme"].map((k) => btn("type", k, { conference: "Conferences", workshop: "Workshops", school: "Schools", programme: "Long programmes" }[k])).join("") + btn("type", "talk", "Seminars and talks");
    $("#echips").innerHTML += `<span style="flex-basis:100%"></span>` + btn("where", "all", "Anywhere") + btn("where", "india", "India") + btn("where", "remote", "Online") + btn("where", "europe", "Europe") + btn("where", "north-america", "North America") + btn("where", "asia-pacific", "Asia–Pacific") +
      `<button data-ek="mine" aria-pressed="${f.mine}">Clusters and X-ray only <small>${n({ mine: true })}</small></button><button data-ek="abs" aria-pressed="${f.abs}">Deadline still open <small>${n({ abs: true })}</small></button>`;
    const list = eventList();
    $("#ecount").textContent = plural(list.length, "event");
    let html = "";
    if (S.esort === "date") {
      let m = "";
      for (const e of list.sort((a, b) => a.start.localeCompare(b.start))) { const k = fmt(e.start < isoOf(midnight()) ? isoOf(midnight()) : e.start, { month: "long", year: "numeric" }); if (k !== m) { html += `<h3 class="month">${esc(k)}</h3>`; m = k; } html += eventCard(e); }
    } else html = list.sort(S.esort === "match" ? (a, b) => b._s - a._s || a.start.localeCompare(b.start) : (a, b) => (open(b) && b.deadline ? 1 : 0) - (open(a) && a.deadline ? 1 : 0) || byDeadline(a, b)).map(eventCard).join("");
    $("#events").innerHTML = html || '<p class="empty">No events match. Try “All meetings” and “Anywhere”.</p>';
  }

  // ── programmes ──────────────────────────────────────────────────────────
  const REGION = { europe: "Europe", india: "India", global: "Worldwide", "north-america": "North America", "asia-pacific": "Asia–Pacific", "latin-america": "Latin America" };
  function prog(p) {
    const w = nextWindow(p), t = S.tracker["p-" + p.id];
    const win = w ? `<p class="window open">${esc(w.label)}: ${esc(fmt(w.deadline))}, ${left(daysUntil(w.deadline))} <small class="muted">(checked ${esc(fmt(w.checked))})</small></p>`
      : `<p class="window muted">${(p.windows || []).length ? "Last known deadline has passed. " : ""}Dates are on the official page${p.verified ? "." : ". Details not checked yet."}</p>`;
    return `<article class="fcard" data-pid="${esc(p.id)}"><h3><a href="${href(p.url)}" target="_blank" rel="noopener">${esc(p.name)}</a></h3><p class="muted">${esc(p.funder)}, ${esc(REGION[p.region] || p.region)}</p>
      <p class="badges">${p.length ? `<span class="b">${esc(p.length)}</span>` : ""}${p.now ? '<span class="b go">Open during the PhD</span>' : ""}</p>${win}<p>${esc(p.who)}</p><p><b>For ${esc(first())}:</b> ${esc(p.fit)}</p>
      <button class="btn ghost${t ? " on" : ""}" data-act="track-p">${t ? "★ Tracked" : "☆ Track"}</button></article>`;
  }
  function renderProgrammes() {
    const sec = (k, h, s) => `<h2>${h}</h2><p class="muted">${s}</p><div class="fgrid">${progs(k).map(prog).join("")}</div>`;
    $("#programmes").innerHTML = sec("visit", "During the PhD", "Stays of one month to two years that a PhD student can apply for.") + sec("fellowship", "After the PhD", "Independent fellowships and the yearly postdoc rounds. Most open once a year, usually in autumn.") +
      sec("ai", "AI and machine learning", "Programmes that welcome people from the physical sciences.") + sec("travel", "Travel money", "For taking a talk or poster to a meeting.");
  }

  // ── tracker ─────────────────────────────────────────────────────────────
  const STATUS = [["saved", "Saved"], ["preparing", "Preparing"], ["applied", "Applied"], ["interview", "Interview"], ["offer", "Offer / accepted"], ["closed", "Closed"]];
  const DOCS = [["cv", "CV"], ["research", "Research statement"], ["letter", "Cover letter"], ["abstract", "Abstract"], ["refs", "Referees asked"]];
  const status = (k) => (STATUS.find((s) => s[0] === k) || STATUS[0])[1];
  function save() { store.set("tracker", S.tracker); const n = Object.keys(S.tracker).length; $("#tcount").textContent = n || ""; }
  function track(id, o) { if (S.tracker[id]) delete S.tracker[id]; else { S.tracker[id] = { id, org: "", location: "", deadline: "", status: "saved", added: isoOf(new Date()), followup: "", notes: "", docs: {}, ...o }; celebrate(); } save(); }
  function tcard(t) {
    const d = daysUntil(t.deadline);
    return `<article class="tcard" data-tid="${esc(t.id)}"><a href="${href(t.url)}" target="_blank" rel="noopener">${esc(t.title)}</a><span class="muted">${esc([t.org, t.location].filter(Boolean).join(", "))}</span>
      <span class="dl ${d === null ? "none" : d < 0 ? "past" : d <= 7 ? "urgent" : ""}">${t.deadline ? (d < 0 ? `Closed ${esc(fmt(t.deadline))}` : `${esc(fmt(t.deadline))}, ${left(d)}`) : "No deadline set"}</span>
      <label>Status <select data-t="status">${STATUS.map(([k, l]) => `<option value="${k}"${t.status === k ? " selected" : ""}>${l}</option>`).join("")}</select></label>
      <label>Deadline <input type="date" data-t="deadline" value="${esc(t.deadline || "")}"></label><label>Follow up on <input type="date" data-t="followup" value="${esc(t.followup || "")}"></label>
      <div class="docs">${DOCS.map(([k, l]) => `<label><input type="checkbox" data-doc="${k}"${t.docs && t.docs[k] ? " checked" : ""}> ${l}</label>`).join("")}</div>
      <textarea data-t="notes" rows="2" aria-label="Notes" placeholder="Notes: contact, what to stress">${esc(t.notes || "")}</textarea><button class="link" data-act="untrack">Remove</button></article>`;
  }
  function renderTracker() {
    const items = Object.values(S.tracker);
    $("#board").innerHTML = items.length ? STATUS.map(([k, l]) => { const c = items.filter((t) => (t.status || "saved") === k).sort(byDeadline); return `<section class="col"><h3>${l} <small>${c.length}</small></h3>${c.map(tcard).join("")}</section>`; }).join("")
      : '<p class="empty">Nothing tracked yet. Press ☆ Track on any opening, event or programme.</p>';
  }
  function ics() {
    const out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Filament//Tracker//EN", "CALSCALE:GREGORIAN"], stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+/, "");
    const e = (s) => String(s || "").replace(/\\/g, "\\\\").replace(/[,;]/g, (c) => "\\" + c).replace(/\r?\n/g, "\\n");
    const add = (uid, from, to, sum, t, alarm) => out.push("BEGIN:VEVENT", `UID:${uid}@filament`, `DTSTAMP:${stamp}`, `DTSTART;VALUE=DATE:${from.replace(/-/g, "")}`, `DTEND;VALUE=DATE:${isoOf(new Date(+date(to) + 1.5 * DAY)).replace(/-/g, "")}`,
      `SUMMARY:${e(sum)}`, `URL:${t.url || ""}`, `DESCRIPTION:${e([t.url, t.notes].filter(Boolean).join("\n"))}`, ...(alarm ? ["BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-P3D", `DESCRIPTION:${e(sum)}`, "END:VALARM"] : []), "END:VEVENT");
    for (const t of Object.values(S.tracker)) {
      if (t.deadline) add(t.id + "-d", t.deadline, t.deadline, "Deadline: " + t.title, t, true);
      if (t.followup) add(t.id + "-f", t.followup, t.followup, "Follow up: " + t.title, t, false);
      if (t.start) add(t.id + "-e", t.start, t.end || t.start, t.title + (t.location ? `, ${t.location}` : ""), t, false);
    }
    return out.concat("END:VCALENDAR").join("\r\n");
  }

  // ── search elsewhere, sources ───────────────────────────────────────────
  function renderSearch() {
    const s = (S.prof && S.prof.search) || {}, terms = (s.terms || []).length ? s.terms : ["postdoc galaxy clusters"], places = (s.places || []).length ? s.places : ["Europe"];
    const q = terms[S.term] || terms[0], p = places[S.place] || places[0], e = encodeURIComponent;
    const links = [["LinkedIn jobs", `https://www.linkedin.com/jobs/search/?keywords=${e(q)}&location=${e(p)}&f_TPR=r2592000`, "Adverts from the last month"], ["LinkedIn posts", `https://www.linkedin.com/search/results/content/?keywords=${e(q)}&sortBy=%22date_posted%22`, "Group leaders announcing openings"],
      ["Google jobs", `https://www.google.com/search?q=${e(q + " " + p)}&ibp=htl;jobs`, "Many job boards at once"], ["AAS Job Register", "https://aas.org/jobregister", "The biggest astronomy board. Look once a week"], ["Bluesky", `https://bsky.app/search?q=${e(q)}`, "Many astronomers post here"], ["X", `https://x.com/search?q=${e(q)}&f=live`, "Latest posts"],
      ["arXiv: X-ray clusters", "https://arxiv.org/search/?query=galaxy+clusters+X-ray&searchtype=all", "Who is publishing now, and so who may be hiring"], ["EURAXESS", "https://euraxess.ec.europa.eu/jobs/search?f%5B0%5D=job_research_field%3A34", "European research jobs, astronomy"]];
    $("#search").innerHTML = `<h2>Search elsewhere</h2><p class="muted">AAS, EURAXESS, LinkedIn and X do not allow automatic reading, so these buttons take you there instead. When something looks good, add it to the tracker.</p>
      <div class="chips">${terms.map((t, i) => `<button data-term="${i}" aria-pressed="${t === q}">${esc(t)}</button>`).join("")}</div><div class="chips">${places.map((t, i) => `<button data-place="${i}" aria-pressed="${t === p}">${esc(t)}</button>`).join("")}</div>
      <div class="links">${links.map(([n, u, d]) => `<a class="lcard" href="${esc(u)}" target="_blank" rel="noopener"><b>${esc(n)}</b><small>${esc(d)}</small></a>`).join("")}</div>`;
  }
  const STAT = { ok: "OK", low: "Fewer than usual", empty: "Nothing found", error: "Error", robots: "Asked not to be read", unverified: "Unconfirmed address failing", pending: "Waiting for the first run" };
  function renderSources() {
    const g = {};
    for (const h of S.data.health || []) (g[h.group] = g[h.group] || []).push(h);
    $("#sources").innerHTML = `<h2>Where everything comes from</h2><p class="muted">${(S.data.health || []).length} sources, read once a day. A source that fails keeps its last good entries for up to 10 days.</p>` +
      Object.entries(g).map(([n, hs]) => `<h3 class="month">${esc(n)}</h3><div class="tablewrap"><table class="health"><thead><tr><th>Source</th><th>Status</th><th>Kept</th><th>Notes</th></tr></thead><tbody>${hs.map((h) => `<tr><td>${/^https?:/.test(h.url || "") ? `<a href="${href(h.url)}" target="_blank" rel="noopener">${esc(h.name)}</a>` : esc(h.name)}${h.verified ? "" : ` <small class="muted">(${esc(h.verification)})</small>`}</td><td><span class="st ${esc(h.status)}">${esc(STAT[h.status] || h.status)}</span></td><td>${h.kept || 0}${h.carried ? ` <small class="muted">(${h.carried} from the last run)</small>` : ""}</td><td class="muted">${esc(h.error || h.note || "")}</td></tr>`).join("")}</tbody></table></div>`).join("");
  }

  // ── tune ────────────────────────────────────────────────────────────────
  const TUNE = [["now", "Open during the PhD"], ["short", "A year or shorter"], ["kinds.postdoc", "Postdocs"], ["kinds.fellowship", "Fellowships"], ["kinds.visit", "Visits and internships"], ["kinds.school", "Schools"], ["kinds.conference", "Conferences"],
    ["regions.india", "India"], ["regions.europe", "Europe"], ["regions.north-america", "North America"], ["regions.asia-pacific", "Asia–Pacific"], ["works.data", "Observations and data"], ["works.theory", "Theory and simulations"], ["works.instrument", "Instruments"], ["sectors.ai", "AI labs"]];
  function renderTune() {
    const t = store.get("tune." + S.pid, { set: {}, scale: {} }), p = S.profiles[S.pid], base = (k) => { const [a, b] = k.split("."); return b ? (p[a] || {})[b] || 0 : p[a] || 0; };
    $("#tune-body").innerHTML = `<h4>Bonus points</h4><div class="tune-grid">${TUNE.map(([k, l]) => { const v = k in (t.set || {}) ? t.set[k] : base(k); return `<label>${esc(l)} <output>${signed(v)}</output><input type="range" min="-60" max="40" data-tune="${k}" value="${v}"></label>`; }).join("")}</div>
      <h4>How much each field counts</h4><div class="tune-grid">${Object.entries(S.data.taxonomy.fields).map(([f, l]) => { const v = Math.round(100 * ((t.scale || {})[f] == null ? 1 : t.scale[f])); return `<label>${esc(l)} <output>${v}%</output><input type="range" min="0" max="200" step="10" data-scale="${f}" value="${v}"></label>`; }).join("")}</div>`;
  }
  const refresh = debounce(() => { rescore(); RENDER[S.tab](); renderNext(); }, 60);

  // ── tabs and events ─────────────────────────────────────────────────────
  const listView = () => { renderFilters(); renderList(); };
  const RENDER = { postdocs: listView, visits: listView, ai: listView, events: renderEvents, programmes: renderProgrammes, tracker: renderTracker, search: renderSearch, sources: renderSources };
  function show(tab) {
    if (!RENDER[tab]) tab = "postdocs";
    S.tab = tab; S.shown = 30;
    $$(".tabs button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === tab)));
    $$(".view").forEach((v) => { v.hidden = v.id !== "view-" + (LIST.has(tab) ? "positions" : tab); });
    RENDER[tab](); writeURL();
  }
  function onCard(e) {
    const chip = e.target.closest("[data-sub]");
    if (chip) {
      if (S.tab === "events") { S.eq = topicLabel(chip.dataset.sub); $("#eq").value = S.eq; renderEvents(); } else { S.f.sub = [chip.dataset.sub]; update(); }
      return;
    }
    const b = e.target.closest("[data-act]");
    if (!b) return;
    if (b.dataset.act === "track-p") {
      const box = b.closest("[data-pid]"), p = S.data.programmes.find((x) => x.id === box.dataset.pid), w = nextWindow(p);
      track("p-" + p.id, { title: p.name, org: p.funder, url: p.url, deadline: w ? w.deadline : "" }); box.outerHTML = prog(p); return;
    }
    const box = b.closest("[data-id]"), j = box && S.byId.get(box.dataset.id);
    if (!j) return;
    if (b.dataset.act === "track") track(j.id, { title: j.title, org: j.org || "", url: j.url, deadline: open(j) ? j.deadline || "" : "", location: j.location || L().countries[j.country] || "", ...(j.start ? { start: j.start, end: j.end } : {}) });
    if (b.dataset.act === "hide") { if (S.hidden.has(j.id)) S.hidden.delete(j.id); else S.hidden.add(j.id); store.set("hidden", [...S.hidden]); renderFilters(); renderList(); return; }
    box.outerHTML = j.start ? eventCard(j) : card(j);
  }
  function bind() {
    $(".tabs").addEventListener("click", (e) => { const b = e.target.closest("[data-tab]"); if (b) { S.preset = null; show(b.dataset.tab); } });
    $("#discs").addEventListener("click", (e) => {
      const b = e.target.closest("[data-preset]"), p = b && PRESETS.find((x) => x.id === b.dataset.preset);
      if (!p) return;
      const off = S.preset === p.id;
      S.f = { ...copy(BLANK), ...(off ? {} : copy(p.f)) }; S.q = ""; $("#q").value = ""; S.preset = off ? null : p.id;
      show(p.tab); update();
      if ($(".tabs").scrollIntoView) $(".tabs").scrollIntoView({ behavior: "smooth", block: "start" });
    });
    $("#profile").addEventListener("change", (e) => { S.pid = e.target.value; rescore(); renderHeader(); if (!$("#tune").hidden) renderTune(); RENDER[S.tab](); writeURL(); });
    $("#theme-btn").addEventListener("click", () => { const o = ["dark", "light", "auto"], n = o[(o.indexOf(store.get("theme", "dark")) + 1) % 3]; store.set("theme", n); applyTheme(n); });
    const tune = (o) => { $("#tune").hidden = !o; $("#tune-btn").setAttribute("aria-expanded", String(o)); if (o) renderTune(); };
    $("#tune-btn").addEventListener("click", () => tune($("#tune").hidden));
    $("#tune-close").addEventListener("click", () => tune(false));
    $("#tune-reset").addEventListener("click", () => { store.del("tune." + S.pid); renderTune(); refresh(); });
    $("#tune").addEventListener("input", (e) => {
      const el = e.target, t = store.get("tune." + S.pid, { set: {}, scale: {} });
      if (el.dataset.tune) { t.set[el.dataset.tune] = +el.value; el.previousElementSibling.textContent = signed(+el.value); }
      if (el.dataset.scale) { t.scale[el.dataset.scale] = +el.value / 100; el.previousElementSibling.textContent = el.value + "%"; }
      store.set("tune." + S.pid, t); refresh();
    });
    const F = $("#filters");
    F.addEventListener("change", (e) => {
      const el = e.target, k = el.dataset.f;
      if (!k) return;
      S.preset = null;
      if (ARR.includes(k)) { const s = new Set(S.f[k]); if (el.checked) s.add(el.value); else s.delete(el.value); S.f[k] = [...s]; }
      else if (BOOL.includes(k)) S.f[k] = el.checked; else S.f[k] = k === "min" ? +el.value : el.value;
      update();
    });
    F.addEventListener("input", (e) => { if (e.target.dataset.f === "min") $("#minout").textContent = e.target.value; });
    F.addEventListener("click", (e) => {
      if (e.target.closest("[data-act=reset]")) { S.f = copy(BLANK); S.q = ""; $("#q").value = ""; S.preset = null; update(); return; }
      const s = e.target.closest("summary");
      if (s && !e.target.closest("input")) { const f = s.parentElement.dataset.field; if (S.open.has(f)) S.open.delete(f); else S.open.add(f); }
    });
    $("#ftoggle").addEventListener("click", () => F.classList.toggle("open"));
    const go = debounce(() => { S.shown = 30; writeURL(); renderList(); }, 140), eg = debounce(renderEvents, 140);
    $("#q").addEventListener("input", (e) => { S.q = e.target.value.trim(); go(); });
    $("#eq").addEventListener("input", (e) => { S.eq = e.target.value.trim(); eg(); });
    $("#sort").addEventListener("change", (e) => { S.sort = e.target.value; writeURL(); renderList(); });
    $("#esort").addEventListener("change", (e) => { S.esort = e.target.value; renderEvents(); });
    $("#echips").addEventListener("click", (e) => { const b = e.target.closest("[data-ek]"); if (!b) return; const k = b.dataset.ek; S.ef[k] = b.dataset.ev || !S.ef[k]; renderEvents(); });
    $("#more").addEventListener("click", () => { S.shown += 30; renderList(); });
    for (const id of ["#list", "#events", "#programmes", "#extra"]) $(id).addEventListener("click", onCard);
    const B = $("#board"), of = (el) => { const a = el.closest("[data-tid]"); return a && S.tracker[a.dataset.tid]; };
    B.addEventListener("change", (e) => { const el = e.target, t = of(el); if (!t) return; if (el.dataset.t) t[el.dataset.t] = el.value; if (el.dataset.doc) { t.docs = t.docs || {}; t.docs[el.dataset.doc] = el.checked; } save(); if (el.dataset.t === "status" || el.dataset.t === "deadline") renderTracker(); });
    B.addEventListener("click", (e) => { const t = e.target.closest("[data-act=untrack]") && of(e.target); if (t) { delete S.tracker[t.id]; save(); renderTracker(); } });
    $("#add-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const o = Object.fromEntries([...new FormData(e.target)].map(([k, v]) => [k, String(v).trim()]));
      if (!o.title) return;
      track("m-" + Date.now(), o); e.target.reset(); renderTracker();
    });
    $("#ics").addEventListener("click", () => download("filament-deadlines.ics", ics(), "text/calendar"));
    $("#export").addEventListener("click", () => download(`filament-tracker-${isoOf(new Date())}.json`, JSON.stringify({ tracker: S.tracker, hidden: [...S.hidden] }, null, 1), "application/json"));
    $("#import").addEventListener("change", async (e) => {
      const f = e.target.files && e.target.files[0];
      if (!f) return;
      try { const d = JSON.parse(await f.text()); if (!d.tracker) throw new Error("no tracker"); Object.assign(S.tracker, d.tracker); (d.hidden || []).forEach((id) => S.hidden.add(id)); store.set("hidden", [...S.hidden]); save(); renderTracker(); } catch (err) { alert("That file is not a Filament backup."); }
      e.target.value = "";
    });
    $("#search").addEventListener("click", (e) => { const b = e.target.closest("[data-term],[data-place]"); if (!b) return; if (b.dataset.term) S.term = +b.dataset.term; else S.place = +b.dataset.place; renderSearch(); });
    document.addEventListener("keydown", (e) => { if (e.key === "/" && !/^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || "")) { e.preventDefault(); (S.tab === "events" ? $("#eq") : $("#q")).focus(); } });
  }

  async function init() {
    applyTheme(store.get("theme", "dark"));
    if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("sw.js").catch(() => {});
    readURL(); bind();
    $("#q").value = S.q; $("#sort").value = S.sort;
    let d;
    try {
      const r = await fetch("jobs.json?v=" + Date.now(), { cache: "no-store" });
      if (!r.ok) throw new Error("HTTP " + r.status);
      d = await r.json();
    } catch (err) {
      $("#today").textContent = "No data yet. The first run on GitHub writes it, and takes about ten minutes.";
      $("#list").innerHTML = '<p class="empty">See RUNBOOK.md, step 1. If the site worked before, check your connection and reload.</p>';
      $(".next").hidden = true;
      return;
    }
    S.data = d; S.jobs = d.jobs || []; S.events = d.events || [];
    S.byId = new Map([...S.jobs, ...S.events].map((x) => [x.id, x]));
    S.ctx = LHScore.makeContext({ taxonomy: d.taxonomy, labels: d.labels, soft_cap: d.profiles.soft_cap, pin_floor: d.profiles.pin_floor });
    for (const p of d.profiles.list) S.profiles[p.id] = p;
    if (!S.profiles[S.pid]) S.pid = d.profiles.default;
    rescore(); renderHeader(); save(); show(S.tab);
    store.set("lastVisit", new Date().toISOString());
    window.Filament = { state: S };
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
