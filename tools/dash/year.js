// Year in the Studio: the recap for one year, hosted by one character (tools/dashsrv/studio.py HOST; nothing
// here names it). Data: /api/progress-summary?year= (tools/progress.py
// year() + the pictures, dashboard.year_payload). Read-only; everything comes from the files.

import {$, esc, ic, setNav} from "./core.js";
import {splitTitle} from "./list.js";

const n0=x=>Number(x||0).toLocaleString();
const pct=x=>`${Math.round(Number(x)*10)/10}%`;
// the quoted title from the ledger; also when something follows the quotes ("My Video" (60 s cut) - ...)
const name=(y,n)=>splitTitle(y.titles[n]||"")[0]||(/^\s*"([^"]+)"/.exec(y.titles[n]||"")||[])[1]||n;

// the host's head: their face picture over their skin colour, in a ring of lantern gold
function host(y,face,size=104){const h=y.host, f=h.faces[face]||Object.values(h.faces)[0];
  return f?`<div class="yhost" style="width:${size}px;height:${size}px;background:${esc(h.skin)}"><img src="${esc(f)}" alt="${esc(h.label)}"></div>`:""}
function say(y,face,html){return `<div class="ysay">${host(y,face)}<div class="ybub">${html}</div></div>`}

// the year a visit means by default: this year, or last year in early January (the recap people look back on)
function defaultYear(){const d=new Date(); return d.getMonth()===0&&d.getDate()<=15?d.getFullYear()-1:d.getFullYear()}

async function showYear(arg){
  setNav("home");
  const yr=/^\d{4}$/.test(arg||"")?+arg:defaultYear(), box=$("#main");
  box.innerHTML=`<div class="page"><div class="phead"><div><h1>Year in the Studio ${yr}</h1><p class="sub">Adding up your year...</p></div></div></div>`;
  let y;
  try{const r=await fetch("/api/progress-summary?year="+yr); if(!r.ok) throw new Error(await r.text()); y=await r.json()}
  catch(e){box.innerHTML=`<div class="page"><h1>Year in the Studio</h1><p class="note">The recap couldn't load: ${esc(e.message)}</p></div>`; return}
  if(decodeURIComponent(location.hash.slice(1)).split("/")[0]!=="@year") return;     // moved on while loading
  if(!y.videos){box.innerHTML=`<div class="page year"><h1 class="vh">Year in the Studio ${yr}</h1>${say(y,"happy",`<b>No videos out in ${yr} yet.</b> Make one and I'll start counting!`)}</div>`; return}

  const best=y.best_video, hooks=Object.entries(y.hooks).sort((a,b)=>b[1].retention-a[1].retention);
  const hmax=Math.max(1,...hooks.map(([,v])=>v.retention));
  const HOOK={big:"Big hooks (something big in the first second)",quiet:"Quiet hooks"};
  const pics=(list,src)=>list.map(([k,c])=>`<div class="ypic"><div class="im" style="${src[k]?`background-image:url('${esc(src[k])}')`:""}"></div>
      <b>${esc(k)}</b><small>in ${c} video${c>1?"s":""}</small></div>`).join("");
  const prev=yr-1, next=yr+1, thisYear=new Date().getFullYear();

  box.innerHTML=`<div class="page year">
    <div class="yhero">
      <div class="ylantern" aria-hidden="true"></div>
      <div><div class="ykick">Year in the Studio</div><h1>${yr}</h1>
        <p class="sub">Everything below comes from your own files: the ledger, your channel numbers and every plan.json.</p></div>
      <div class="ynav"><a class="btn ghost" href="#@year/${prev}">${ic("chevl",14)} ${prev}</a>${next<=thisYear?`<a class="btn ghost" href="#@year/${next}">${next} ${ic("chevr",14)}</a>`:""}</div>
    </div>

    ${say(y,"joy",`<b>You put out ${y.videos} video${y.videos>1?"s":""} this year!</b> That's ${y.minutes} minutes of story,
      ${n0(y.words)} words spoken and ${n0(y.beats)} beats staged. ${y.first?`It started with <i>${esc(name(y,y.first))}</i>`:""}${y.latest&&y.latest!==y.first?` and, so far, ends with <i>${esc(name(y,y.latest))}</i>.`:"."}`)}
    <div class="ystats">
      <div class="ystat"><div class="v">${y.videos}</div><div class="k">videos out</div></div>
      <div class="ystat"><div class="v">${y.minutes}</div><div class="k">minutes of story</div></div>
      <div class="ystat"><div class="v">${n0(y.words)}</div><div class="k">words spoken</div></div>
      <div class="ystat"><div class="v">${y.longest_streak}</div><div class="k">week${y.longest_streak===1?"":"s"} in a row, at best</div></div>
    </div>

    ${best?`<div class="ycard ybest">
      <a href="#${esc(best.name)}" class="yposter" style="${y.posters[best.name]?`background-image:url('${esc(y.posters[best.name])}')`:""}"></a>
      <div>${say(y,"love",`<b>Your best one: <i>${esc(name(y,best.name))}</i>.</b> It kept viewers watching ${pct(best.retention)} of the way on average.
        ${best.early?`<small class="yearly">That number is from its first days, so it may still move.</small>`:""}`)}
        <p class="ytl">${esc(splitTitle(best.title)[1])}</p></div></div>`:""}

    ${hooks.length?`<div class="ycard">${say(y,"determined",hooks.length>1
        ?`<b>${esc(HOOK[hooks[0][0]]||hooks[0][0])} won.</b> They kept ${pct(hooks[0][1].retention)} on average, against ${pct(hooks[1][1].retention)} for ${esc((HOOK[hooks[1][0]]||hooks[1][0]).toLowerCase())}.`
        :`<b>Every measured video opened with a ${esc(hooks[0][0])} hook</b>, keeping ${pct(hooks[0][1].retention)} on average.`)}
      <div class="ybars">${hooks.map(([h,v])=>`<div class="ybar"><span>${esc(HOOK[h]||h)} <small>${v.videos} video${v.videos>1?"s":""}</small></span>
        <i style="--w:${Math.round(v.retention/hmax*100)}%"><b>${pct(v.retention)}</b></i></div>`).join("")}</div></div>`:""}

    <div class="ycols">
      <div class="ycard">${say(y,"grin",`<b>${y.sets_used} different places.</b> These you kept coming back to:`)}
        <div class="ypics">${pics(y.top_sets,y.set_pics)}</div></div>
      <div class="ycard">${say(y,"wink",`<b>${y.cast_used} characters cast.</b> Your regulars:`)}
        <div class="ypics tall">${pics(y.top_cast,y.cast_pics)}</div></div>
    </div>

    <div class="ycard">${say(y,"laugh",`<b>${y.ideas.saved} ideas saved, ${y.ideas.made} made, ${y.ideas.dropped} dropped.</b>
      Dropping the weak ones is half the job.${y.busiest_month?` Your busiest month was ${esc(y.busiest_month[0])}, with ${y.busiest_month[1]} video${y.busiest_month[1]>1?"s":""}.`:""}`)}</div>

    <h2 class="h2" style="margin-top:28px">Every video of ${yr}</h2>
    <div class="ywall">${y.names.map(n=>`<a href="#${esc(n)}" title="${esc(name(y,n))}"><div class="yposter" style="${y.posters[n]?`background-image:url('${esc(y.posters[n])}')`:""}"></div>
      <b>${esc(name(y,n))}</b><small>${esc(y.dates[n])}</small></a>`).join("")}</div>
    ${say(y,"happy",`<b>Here's to ${next}!</b> Same rules as always: better stories, not more of them.`)}
  </div>`;
}

export {showYear};
