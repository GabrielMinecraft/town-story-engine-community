// Home's splash text (#97): a short line on a small tilted sticker under the greeting that changes on every visit,
// after a game's title-screen splash. Part of the game layer: hidden when the gamify switch is off (Settings).
// The written lines are tools/dash/splashes.json ("lines", and "dates" for one day of the year, MM-DD); lines made
// from your own work (best stay rate, videos made, the streak, a render running) come from what Home already
// loaded (/api/home, /api/progress-summary, the video list), so nothing leaves the computer. A different line from
// last time (localStorage "splash:last"); a click shows the next one. Decoration only: aria-hidden.
import {S, store, gameOn} from "./core.js";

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

function show(el, text) {
  cur = text;
  store.set("splash:last", text);
  el.textContent = text;
}

// put the splash on Home's greeting box. again: Home refreshing itself (a render is running), so keep the line
export async function splash(hello, h, pg, again) {
  if (!hello || !gameOn()) return;
  const spl = await written();
  if (!hello.isConnected) return;                  // Home was redrawn or left while the lines loaded
  const pool = [...new Set([...((spl && spl.lines) || []), ...fromWork(h, pg)]
    .filter(s => typeof s === "string" && s.trim()).map(s => s.trim()))];
  const day = dayLine(spl);
  if (!pool.length && !day) return;
  let text;
  if (again && cur) text = cur;
  else if (day && store.get("splash:day") !== mmdd(new Date())) { text = day; store.set("splash:day", mmdd(new Date())); }
  else text = pick(day ? pool.concat(day) : pool, store.get("splash:last"));
  const el = document.createElement("span");
  el.className = "splash";
  el.setAttribute("aria-hidden", "true");
  el.title = "Click for another line";
  (hello.querySelector(":scope>div") || hello).appendChild(el);    // under the greeting's words, left of the button
  show(el, text);
  el.onclick = () => show(el, pick(day ? pool.concat(day) : pool, cur));
}
