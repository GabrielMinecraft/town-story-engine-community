// Shared by every page: $, esc, the icon set, local storage, the state object S, little formatters, markdown, the
// side-rail highlight, and the cut-off-text marker.

const $=s=>document.querySelector(s);
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const S={current:null, gallery:[], gi:0, VIDS:[], shown:[], ideaF:"", ideaJump:null, caps:[], pollT:null, curBeat:null, studioStop:null};   // what more than one module reassigns (imports are read-only)
const store={get:k=>{try{return localStorage.getItem(k)}catch(e){return null}},set:(k,v)=>{try{v==null?localStorage.removeItem(k):localStorage.setItem(k,v)}catch(e){}}};
// ------------------------------------------------ icons (24px line icons, drawn with the text colour)
const IC={home:'<path d="M3 11 12 4l9 7"/><path d="M5 10v10h14V10"/>',
  motion:'<circle cx="5" cy="17" r="2.5"/><path d="M7.5 17H16a5 5 0 0 0 0-10H8m4-4L8 7l4 4"/>',
  download:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
  film:'<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M7 3v18M17 3v18M3 8h4M3 16h4M17 8h4M17 16h4M3 12h18"/>',
  flask:'<path d="M9 3h6M10 3v6l-5.6 9.7A1.5 1.5 0 0 0 5.7 21h12.6a1.5 1.5 0 0 0 1.3-2.3L14 9V3"/><path d="M7.5 15h9"/>',
  bulb:'<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.6 10.8c.6.5 1 1.2 1 2V16h5.2v-.2c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/>',
  box:'<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="m3 8 9 5 9-5M12 13v8"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  cal:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
  gear:'<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  search:'<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  check:'<path d="M20 6 9 17l-5-5"/>',
  alert:'<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
  spin:'<path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/>',
  pencil:'<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  upload:'<path d="M12 16V4M7 9l5-5 5 5"/><path d="M4 20h16"/>',
  arrow:'<path d="M5 12h14M13 6l6 6-6 6"/>', chevl:'<path d="m15 18-6-6 6-6"/>', chevr:'<path d="m9 18 6-6-6-6"/>',
  bell:'<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.9 1.9 0 0 0 3.4 0"/>',
  play:'<path d="M7 4v16l13-8z"/>', redo:'<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
  plus:'<path d="M12 5v14M5 12h14"/>', x:'<path d="M18 6 6 18M6 6l12 12"/>',
  copy:'<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>',
  ext:'<path d="M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  doc:'<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h5"/>',
  image:'<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
  mic:'<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
  lock:'<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  list:'<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  grid:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>', term:'<path d="m4 17 6-6-6-6M12 19h8"/>',
  pin:'<path d="M12 17v5M9 3h6l-1 6 4 4H6l4-4z"/>',
  link:'<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
  trash:'<path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/>', star:'<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z"/>',
  kbd:'<rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/>',
  help:'<circle cx="12" cy="12" r="9"/><path d="M9.5 9.2a2.6 2.6 0 1 1 3.6 2.4c-.7.3-1.1.9-1.1 1.6v.6"/><path d="M12 17h.01"/>',
  office:'<rect x="2" y="10" width="13" height="10" rx="2"/><path d="m15 14 6-3v8l-6-3"/><circle cx="5.5" cy="6" r="2.5"/><circle cx="11.5" cy="6" r="2.5"/>',
  user:'<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  map:'<path d="m9 4-6 3v13l6-3 6 3 6-3V4l-6 3z"/><path d="M9 4v13M15 7v13"/>',
  tag:'<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z"/><circle cx="7.5" cy="7.5" r="1.5"/>',
  paw:'<circle cx="12" cy="15.5" r="3.5"/><circle cx="5.5" cy="10" r="2"/><circle cx="18.5" cy="10" r="2"/><circle cx="9" cy="5.5" r="1.8"/><circle cx="15" cy="5.5" r="1.8"/>',
  pose:'<circle cx="13" cy="4.5" r="2"/><path d="M9 21l3-6 3 2v4M6 12l3-3.5 4 1 3 3.5"/>',
  smile:'<circle cx="12" cy="12" r="9"/><path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01"/>',
  volume:'<path d="M11 5 6 9H2v6h4l5 4z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/>',
  music:'<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  palette:'<path d="M12 3a9 9 0 0 0 0 18c1.1 0 1.7-.8 1.7-1.7 0-.5-.2-.9-.5-1.2-.3-.3-.5-.7-.5-1.2 0-.9.8-1.7 1.7-1.7H16a5 5 0 0 0 5-5c0-4-4-7.2-9-7.2z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10.5" cy="7" r="1"/><circle cx="15" cy="7.5" r="1"/>',
  chat:'<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
  key:'<circle cx="8" cy="15" r="4"/><path d="m10.8 12.2 8.7-8.7M17 6l2.5 2.5M14.5 8.5 17 11"/>',
  cpu:'<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>',
  pulse:'<path d="M3 12h4l3-8 4 16 3-8h4"/>',
  chart:'<path d="M3 21h18M6 17v-6M11 17V5M16 17v-9M21 17v-3"/>',
  run:'<circle cx="14" cy="4" r="2"/><path d="m6 21 4-6 3 2 1-6-4-2-3 3M13 11l4 3 3-1M14 17l1 4"/>'};
const ic=(n,s=16)=>`<svg class="ic" width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${IC[n]||""}</svg>`;
document.querySelectorAll("[data-ic]").forEach(e=>e.insertAdjacentHTML("afterbegin",ic(e.dataset.ic,e.closest(".mainnav")?18:16)));

// ------------------------------------------------ cut-off text: anything shortened with "..." shows the whole text
// on hover, and (unless it sits inside a link, whose click opens something) a click opens it in place.
const CUT_SEL=".card b,.card small,.used,.vc .vt,.vc .vn,.vc .vs,.task .ht,.hn,.nx .rl,.fr small,.stat .s,.track a span,table.hist .hv2 small";
function markCuts(){
  document.querySelectorAll(CUT_SEL).forEach(el=>{
    if(el.classList.contains("open")) return;
    const cut=el.scrollWidth>el.clientWidth+1||el.scrollHeight>el.clientHeight+1;
    if(cut&&!el.title) el.title=el.textContent.replace(/\s+/g," ").trim();
    el.classList.toggle("cut",cut&&!el.closest("a"));
  });
}
let cutRaf=0;
const queueCuts=()=>{cancelAnimationFrame(cutRaf); cutRaf=requestAnimationFrame(markCuts)};
new MutationObserver(queueCuts).observe(document.body,{childList:true,subtree:true});
addEventListener("resize",queueCuts);
document.addEventListener("click",e=>{const el=e.target.closest&&e.target.closest(".cut,.cut.open");
  if(!el||e.target.closest("a,button")) return;
  e.stopPropagation(); el.classList.toggle("open")},true);

// ------------------------------------------------ keyboard (#25): anything with role="button" that isn't a real
// <button> (a picture, a beat in the strip, a thumbnail pick) works with Enter and Space like one. Its own handler
// can take the key first (preventDefault), as the idea rows do.
document.addEventListener("keydown",e=>{
  if(e.defaultPrevented||e.ctrlKey||e.metaKey||e.altKey||(e.key!=="Enter"&&e.key!==" ")) return;
  const t=e.target; if(!t.matches||!t.matches('[role="button"]:not(button)')) return;
  e.preventDefault(); t.click()});

// ------------------------------------------------ refreshes that keep your place (#25). keepPlace(rebuild, root)
// runs a rebuild of root (default #main) and then puts focus back on the same control if the rebuild took it away
// (matched by id, else its tag with its data-* attributes, href and name, else its text) and keeps #main's scroll.
// setHTML(el, html) does the same for one panel, and leaves it alone when nothing changed.
const sigOf=el=>{if(el.id) return "#"+el.id;
  const k=[...el.attributes].filter(a=>/^data-|^(href|name)$/.test(a.name)).map(a=>`|${a.name}=${a.value}`).sort().join("");
  return el.tagName+(k||"|"+el.textContent.trim().slice(0,60))};
function keepPlace(rebuild,root){
  root=root||$("#main"); const m=$("#main"), top=m?m.scrollTop:0, a=document.activeElement;
  const had=a&&a!==document.body&&a!==root&&root.contains(a), sig=had?sigOf(a):"";
  const nth=had?[...root.querySelectorAll(a.tagName)].filter(e=>sigOf(e)===sig).indexOf(a):0;
  rebuild();
  if(m&&m.scrollTop!==top) m.scrollTop=top;
  if(!had||a.isConnected) return;
  const now=document.activeElement; if(now&&now!==document.body&&now!==document.documentElement) return;   // moved on
  const same=[...root.querySelectorAll(a.tagName)].filter(e=>sigOf(e)===sig), t=same[nth]||same[0];
  if(t) t.focus({preventScroll:true});
}
function setHTML(el,html){
  if(!el) return false;
  if(el._h===html&&el._n===el.innerHTML) return false;     // the same as last time (and nobody else changed it)
  keepPlace(()=>{el.innerHTML=html},el); el._h=html; el._n=el.innerHTML; return true;
}

// ------------------------------------------------ refreshes wait while you type (#25). whenIdle(key, fn) runs a page's
// automatic refresh now, unless you're typing on the page: in a text box (or a list), or with words in a box that
// you haven't saved. Then it waits and runs once you're done (you leave the box with nothing unsaved in it), so a
// half-written note isn't rebuilt away under you, even while you reach for its Save button. A refresh only runs on
// the page that asked for it. Buttons don't hold it up: focus on Stop keeps its place (keepPlace) and the numbers
// keep coming.
const TEXT="textarea,select,input:not([type=button],[type=submit],[type=reset],[type=checkbox],[type=radio],[type=range],[type=color],[type=file],[type=search])";
const typing=()=>{const a=document.activeElement, m=$("#main"); if(!m) return false;
  if(a&&m.contains(a)&&(a.isContentEditable||a.matches(TEXT))) return true;
  return [...m.querySelectorAll("textarea,input[type=text]")].some(e=>e.offsetParent&&e.value.trim()&&e.value!==e.defaultValue)};
const held=new Map();
function whenIdle(key,fn){
  if(!typing()){held.delete(key); return fn()}
  held.set(key,{fn,at:location.hash});
}
const catchUp=()=>setTimeout(()=>{
  if(!held.size||typing()) return;
  [...held].forEach(([k,h])=>{held.delete(k); if(h.at===location.hash) h.fn()})},400);
document.addEventListener("focusout",catchUp); document.addEventListener("input",catchUp);

// ------------------------------------------------ formatters: 1:05.3 / 12 min / 1.2 GB / 5 min ago
const fmt=s=>{s=Math.max(0,s);const m=Math.floor(s/60);return m+":"+(s-m*60).toFixed(1).padStart(4,"0")};
const dur=s=>s>=3600?Math.floor(s/3600)+" h "+Math.round(s%3600/60)+" min":s>=60?Math.round(s/60)+" min":s+" s";
const gb=b=>b>=1e9?(b/1e9).toFixed(1)+" GB":(b/1e6).toFixed(0)+" MB";
const ago=t=>{const s=Math.max(0,Date.now()/1000-t);return s<90?"just now":s<5400?Math.round(s/60)+" min ago":s<129600?Math.round(s/3600)+" h ago":Math.round(s/86400)+" days ago"};

// ------------------------------------------------ small markdown (planning docs): headings, tables, lists, bold, code
function md(src,post,firstLevel=3){                        // post: optional extra pass over each line's html
  const parents=[];                                        // Markdown depths still enclosing the next heading
  const inline=s=>(post||(h=>h))(esc(s).replace(/`([^`]+)`/g,"<code>$1</code>").replace(/\*\*([^*]+)\*\*/g,"<b>$1</b>").replace(/(^|\W)_([^_]+)_(?=\W|$)/g,"$1<i>$2</i>"));
  const L=src.replace(/\r/g,"").split("\n"), out=[]; let i=0;
  while(i<L.length){
    const l=L[i];
    if(/^\s*\|/.test(l)){                                  // table
      const rows=[]; while(i<L.length&&/^\s*\|/.test(L[i])) rows.push(L[i++]);
      const cells=r=>r.trim().replace(/^\||\|$/g,"").split("|").map(c=>c.trim());
      const body=rows.filter(r=>!/^\s*\|[\s:|-]+\|\s*$/.test(r));
      out.push(`<div class="mdt"><table>${body.map((r,k)=>`<tr>${cells(r).map(c=>k?`<td>${inline(c)}</td>`:`<th>${inline(c)}</th>`).join("")}</tr>`).join("")}</table></div>`);
      continue;
    }
    let m;
    if((m=l.match(/^(#{1,4})\s+(.*)/))){
      const depth=m[1].length, tag="h"+(depth+2);
      while(parents.length&&parents[parents.length-1]>=depth) parents.pop();
      // Keep the original tags for styling and ## section links; close gaps in the accessible outline.
      out.push(`<${tag} aria-level="${firstLevel+parents.length}">${inline(m[2])}</${tag}>`);
      parents.push(depth); i++; continue;
    }
    if(/^\s*[-*]\s+/.test(l)){const it=[];       // an indented line that isn't a bullet continues the one above
      while(i<L.length&&(/^\s*[-*]\s+/.test(L[i])||(it.length&&/^\s+\S/.test(L[i])&&!/^\s*\|/.test(L[i]))))
        /^\s*[-*]\s+/.test(L[i])?it.push(L[i++].replace(/^\s*[-*]\s+/,"")):it[it.length-1]+=" "+L[i++].trim();
      out.push(`<ul>${it.map(x=>`<li>${inline(x)}</li>`).join("")}</ul>`);continue}
    if(!l.trim()){i++;continue}
    const p=[];while(i<L.length&&L[i].trim()&&!/^\s*\||^#{1,4}\s|^\s*[-*]\s+/.test(L[i]))p.push(L[i++]);
    out.push(`<p>${p.map(inline).join("<br>")}</p>`);
  }
  return out.join("");
}

// ------------------------------------------------ the side rail: highlight the page you're on
function setNav(k){[["navv","home"],["navl","videos"],["nava","assets"],["navo","studio"],["navh","history"],["navm","moves"],["navc","channel"],["navn","notes"],["navk","health"],["navi","ideas"],["navsl","scriptlab"],["navs","settings"]].forEach(([id,w])=>{const a=$("#"+id); a.classList.toggle("on",k===w);
  if(k===w) a.setAttribute("aria-current","page"); else a.removeAttribute("aria-current")})}
// "smooth" for scrollIntoView / scrollTo, unless the system asks for less motion (then it jumps)
const smooth=()=>matchMedia("(prefers-reduced-motion: no-preference)").matches?"smooth":"auto";

// Golden Lantern's switch: settings.json "gamify", put on <body> by the server (Settings changes it live).
// Off hides the game layer (This week, the year banner, the Studio's rewards and celebrations); progress is still counted.
const gameOn=()=>document.body.dataset.gamify!=="off";
const chimeOn=()=>document.body.dataset.chime==="on";
// the user's level (#41, settings.json "level"), put on <body> by the server like the switch above: the video page
// opens simple for a beginner and folds Logs below advanced
const userLevel=()=>["beginner","intermediate","advanced"].includes(document.body.dataset.level)?document.body.dataset.level:"beginner";
// Labs (#107, settings.py LABS): <body data-labs> lists every experimental feature, data-labs-off the ones turned
// off (Settings > Labs changes them live). A feature not in data-labs has been promoted: always on, no badge.
const labList=a=>(document.body.dataset[a]||"").split(" ").filter(Boolean);
const labOn=k=>!labList("labsOff").includes(k);
const labBadge=k=>labList("labs").includes(k)?`<span class="labtag" title="Experimental (Labs): turn it on or off in Settings > Labs">\u{1F9EA}<span class="vh"> Experimental</span></span>`:"";

export {S, $, esc, store, ic, fmt, dur, md, gb, setNav, ago, gameOn, chimeOn, smooth, userLevel, keepPlace, setHTML, whenIdle, labOn, labBadge};
