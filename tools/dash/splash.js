// The splash text (#97): a short line under the rail's logo (under the open page's title on narrow screens) that
// changes on every visit (the same line on every page while you move around), after a game's title-screen splash. Part of the game layer: hidden when the gamify switch is off (Settings).
// The written lines are tools/dash/splashes.json ("lines", and "dates" for one day of the year, MM-DD); lines made
// from your own work (best stay rate, videos made, the streak, a render running) come from what Home already
// loaded (/api/home, /api/progress-summary, the video list), so nothing leaves the computer. A different line from
// last time (localStorage "splash:last"); a click shows the next one. Decoration only: aria-hidden.
import {S, store} from "./core.js";

let SPL = null, cur = null;
function written() {
  if (!SPL) SPL = fetch("/dash/splashes.json").then(r => r.ok ? r.json() : {}).catch(() => ({}));
  return SPL;
}

// lines from your own videos and progress: only what's true and worth a cheer
function fromWork(h, pg) {
  const out = [], vids = S.VIDS || [], up = vids.filter(v => v.uploaded).length;
  const rec = pg && pg.records, wk = pg && pg.this_week;
  if (rec && Array.isArray(rec.best_retention) && rec.best_retention[1] != null)
    out.push(`${rec.best_retention[0]} kept ${Math.round(rec.best_retention[1])}% of viewers!`);
  if (vids.length >= 2) out.push(`${vids.length} videos made!`);
  if (up >= 2) out.push(`${up} videos out!`);
  if (wk && wk.streak >= 2) out.push(`${wk.streak} weeks in a row!`);
  if (rec && rec.longest_streak >= 3 && (!wk || rec.longest_streak > wk.streak)) out.push(`Best streak: ${rec.longest_streak} weeks!`);
  const fixed = pg && pg.clean && pg.clean.problems_fixed;
  if (fixed >= 5) out.push(`${fixed} check problems fixed!`);
  if (h && h.ideas_total >= 5) out.push(`${h.ideas_total} ideas waiting!`);
  const rendering = ((h && h.videos) || []).find(v => (v.items || []).some(i => i.kind === "render"));
  if (rendering) out.push(`Now rendering: ${rendering.name}!`);
  return out;
}

const mmdd = d => String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");

// the day's line: the written one for today's date, else the anniversary of the first video out (ledger date)
function dayLine(spl) {
  const now = new Date(), k = mmdd(now), dates = (spl && spl.dates) || {};
  if (typeof dates[k] === "string" && dates[k].trim()) return dates[k];
  const first = (S.VIDS || []).filter(v => v.uploaded && /^\d{4}-\d\d-\d\d$/.test(v.date || "")).map(v => v.date).sort()[0];
  if (first && first.slice(5) === k) {
    const yrs = now.getFullYear() - +first.slice(0, 4);
    if (yrs >= 1) return yrs === 1 ? "One year of videos!" : `${yrs} years of videos!`;
  }
  return null;
}

function pick(pool, not) {
  const ok = pool.filter(x => x !== not);
  const from = ok.length ? ok : pool;
  return from[Math.floor(Math.random() * from.length)];
}

// every copy of the line shows the same text: the one under the logo and the one under the page's title
function show(text) {
  cur = text;
  store.set("splash:last", text);
  document.querySelectorAll(".splash").forEach(el => { el.textContent = text; });
}

let lastH = null, lastPg = null, pool = [], day = null;
const next = () => { if (pool.length || day) show(pick(day ? pool.concat(day) : pool, cur)); };

function make(cls, into, after) {
  const el = document.createElement("span");
  el.className = "splash " + cls;
  el.setAttribute("aria-hidden", "true");
  el.title = "Click for another line";
  el.textContent = cur || "";
  el.onclick = next;
  if (after) after.after(el); else into.appendChild(el);
  return el;
}

// the copy for when the rail's logo is folded away (narrow windows, phones; the CSS shows one or the other): under
// the title of whichever sidebar page is open (Home's greeting, else the page head's words). Pages redraw themselves
// (filters, saves, Home's refresh during a render), so a watcher on #main puts it back with the same line.
function place() {
  if (!document.querySelector(".rail .splash.spl-rail")) {
    const brand = document.querySelector(".rail .brand");
    if (brand) make("spl-rail", null, brand);
  }
  const into = document.querySelector("#main .hello>div") || document.querySelector("#main .page>.phead>div");
  if (into && !into.querySelector(":scope>.splash")) make("spl-page", into, null);
}
let watching = false;
function watch() {
  if (watching) return;
  const main = document.getElementById("main");
  if (!main) return;
  watching = true;
  new MutationObserver(() => place()).observe(main, {childList: true, subtree: true});
}

// the pool: the written lines plus the ones from your own work (Home's last data, else just the video list)
async function refill() {
  const spl = await written();
  pool = [...new Set([...((spl && spl.lines) || []), ...fromWork(lastH, lastPg)]
    .filter(s => typeof s === "string" && s.trim()).map(s => s.trim()))];
  day = dayLine(spl);
}
function fresh() {
  if (!pool.length && !day) return null;
  if (day && store.get("splash:day") !== mmdd(new Date())) { store.set("splash:day", mmdd(new Date())); return day; }
  return pick(day ? pool.concat(day) : pool, store.get("splash:last"));
}

// the router, on every page change: one line per visit (opening or reloading the dashboard picks it), the same on
// every page you move to; a click shows the next one
export async function pageSplash() {
  watch();
  await refill();
  if (!cur) { const t = fresh(); if (t) show(t); }
  place();
}

// Home, once its data is in: the lines from your own work join the pool. The router has already picked this visit's
// line; only a first visit with nothing picked yet takes one now
export async function splash(hello, h, pg) {
  lastH = h; lastPg = pg;
  await refill();
  if (!cur) { const t = fresh(); if (t) show(t); }
  place();
}
