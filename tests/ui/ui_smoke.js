// Clicks through the whole site in a headless DOM and fails on any script error.
//   npm install jsdom@24
//   python scraper/scrape.py --offline --out /tmp/jobs.json
//   node tests/ui/ui_smoke.js /tmp/jobs.json
const fs = require("fs"), path = require("path"), { JSDOM, VirtualConsole } = require("jsdom");
const DOCS = path.join(__dirname, "..", "..", "docs"), read = (f) => fs.readFileSync(path.join(DOCS, f), "utf8");
const data = JSON.parse(fs.readFileSync(process.argv[2] || path.join(DOCS, "jobs.json"), "utf8")), errors = [], vc = new VirtualConsole();
vc.on("jsdomError", (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
vc.on("error", (e) => errors.push(String(e)));
const dom = new JSDOM(read("index.html").replace(/<script src="[^"]+"><\/script>/g, ""), { url: "https://example.org/filament/", runScripts: "outside-only", pretendToBeVisual: true, virtualConsole: vc });
const w = dom.window, d = w.document;
const RealDate = w.Date, T0 = RealDate.parse("2026-12-23T09:00:00");
w.Date = class extends RealDate { constructor(...a) { if (a.length) super(...a); else super(T0); } static now() { return T0; } };
w.fetch = async () => ({ ok: true, json: async () => JSON.parse(JSON.stringify(data)) });
for (const f of ["score.js", "sky.js", "app.js"]) w.eval(read(f));
const $ = (s) => d.querySelector(s), $$ = (s) => [...d.querySelectorAll(s)], tick = (n = 30) => new Promise((r) => setTimeout(r, n));
const ok = (c, m) => { if (c) console.log("  ok  " + m); else errors.push("FAIL: " + m); };
const click = async (el) => { el.dispatchEvent(new w.MouseEvent("click", { bubbles: true })); await tick(); };
const change = async (el, v) => { if (v !== undefined) el.value = v; el.dispatchEvent(new w.Event("change", { bubbles: true })); await tick(); };
const type = async (el, v) => { el.value = v; el.dispatchEvent(new w.Event("input", { bubbles: true })); await tick(220); };
const tab = (t) => click($(`.tabs [data-tab="${t}"]`)), cards = () => $$("#list .job"), job = (el) => data.jobs.find((j) => j.id === el.dataset.id);
(async () => {
  await tick(60);
  ok(/Riya/.test($("#hello").textContent) && /postdocs and fellowships are open/.test($("#today").textContent), "hero greets her and sums up the day");
  ok(!$("#portrait").hidden && $("#portrait img").getAttribute("src") === "riya.svg", "her avatar is shown");
  const q0 = $("#quip").textContent; await click($("#portrait")); ok(q0 && $("#quip").textContent !== q0, "tapping the avatar changes the line");
  const n0 = cards().length;
  ok(n0 > 10 && cards().every((c) => ["postdoc", "fellowship", "scientist", "other"].includes(job(c).kind)), `postdoc tab (${n0} cards)`);
  ok(/Galaxy Clusters/.test(cards()[0].textContent) && /Why \d+/.test(cards()[0].textContent), "a cluster postdoc leads, with its reasons");
  ok($$("#next .due-card").length >= 4, "next deadlines are listed");
  await click($('#discs [data-preset="clusters"]'));
  ok(cards().length > 0 && cards().length < n0 && cards().every((c) => job(c).topics.some((t) => /^(clusters|xray)/.test(t))), "quick pick filters to clusters and X-ray");
  await click($('#filters [data-act="reset"]'));
  await type($("#q"), "xrism"); ok(cards().length >= 1 && cards().length <= 4, "search works"); await type($("#q"), "");
  await change($("#sort"), "deadline"); const dl = cards().map((c) => job(c).deadline).filter(Boolean); ok(dl.join() === [...dl].sort().join(), "deadline sort is in order"); await change($("#sort"), "match");
  await click(cards()[0].querySelector('[data-act="track"]')); ok($("#tcount").textContent === "1", "tracking an opening");
  const hid = cards()[1].dataset.id; await click(cards()[1].querySelector('[data-act="hide"]')); ok(!cards().some((c) => c.dataset.id === hid), "hiding an opening");
  await change($("#profile"), "ai-ml"); await tab("ai"); ok(/AI and machine/.test($("#listhead").textContent) && $$("#extra .fcard").length >= 4, "AI tab shows programmes too"); await change($("#profile"), "riya");
  await tab("visits"); ok($$("#extra .fcard").length >= 8 && /ESO Chile/.test($("#extra").textContent) && /1 to 4 months/.test($("#extra").textContent), "visits tab lists the programmes");
  await click($('[data-pid="eso-chile"] [data-act="track-p"]')); ok(JSON.parse(w.localStorage.getItem("fl.tracker"))["p-eso-chile"].deadline === "2027-01-15", "tracking a programme keeps its deadline");
  await tab("events"); const ev = $$("#events .event").length; ok(ev >= 18 && $$("#events .month").length >= 5, `events timeline (${ev})`);
  await click($('#echips [data-ek="mine"]')); ok($$("#events .event").length < ev && $$("#events .event").length > 4, "clusters and X-ray only"); await click($('#echips [data-ek="mine"]'));
  await click($('#echips [data-ev="india"]')); ok($$("#events .event").length >= 3, "events in India"); await click($('#echips [data-ek="where"][data-ev="all"]'));
  const x = $$("#events .event").find((e) => /XRISM 2027/.test(e.textContent)); ok(x && /Abstracts/.test(x.textContent) && /5 Feb 2027/.test(x.textContent), "XRISM 2027 with its abstract deadline");
  await click(x.querySelector('[data-act="track"]')); ok($("#tcount").textContent === "3", "tracking an event");
  await tab("programmes"); ok($$("#programmes .fcard").length === data.programmes.length, "all programmes shown");
  await tab("tracker"); ok($$("#board .tcard").length === 3, "tracker shows everything");
  await change($('#board [data-t="status"]'), "applied"); ok($$("#board .col")[2].querySelector(".tcard"), "status moves the card");
  const f = $("#add-form"); f.querySelector("[name=title]").value = "Email from a group leader"; f.dispatchEvent(new w.Event("submit", { bubbles: true, cancelable: true })); await tick(); ok($$("#board .tcard").length === 4, "adding by hand");
  let ics = ""; w.URL.createObjectURL = (b) => { const r = new w.FileReader(); r.onload = () => (ics = r.result); r.readAsText(b); return "blob:x"; }; w.URL.revokeObjectURL = () => {};
  await click($("#ics")); await tick(60); ok(/Deadline: XRISM 2027/.test(ics) && /DTSTART;VALUE=DATE:20270601/.test(ics) && /DTEND;VALUE=DATE:20270605/.test(ics), "calendar file has deadlines and the meeting itself");
  await tab("search"); ok($$("#search .lcard").length === 8, "search elsewhere");
  await tab("sources"); ok($$("#sources tbody tr").length === data.health.length, "sources table");
  await tab("postdocs"); const sc = () => w.Filament.state.jobs.filter((j) => j.region === "india")[0]._s, before = sc();
  await click($("#tune-btn")); await type($('[data-tune="regions.india"]'), "40"); ok(sc() > before, `tuning lifts India (${before} to ${sc()})`); await click($("#tune-reset")); await tick(120); ok(sc() === before, "reset puts it back");
  const S = w.Sky.state; ok(S.Sp.base.length === 40000 && Math.max(...S.X.img) > 1, "spectrum and X-ray image simulated");
  $("#bin").value = "100"; w.Sky.drawSpec();
  console.log(errors.length ? "\n" + errors.join("\n") : "\nAll checks passed, no script errors."); process.exit(errors.length ? 1 : 0);
})();
