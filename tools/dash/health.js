// The Health page (the picture check over every video + the computer setup) and Home's health banner.

import {S, $, esc, ic, setNav, ago, whenIdle} from "./core.js";
import {renderList} from "./list.js";

// ------------------------------------------------ health: the picture check over every video + the computer setup
// /api/health runs tools/checkall.py live (plan.json only, under a second) and returns the last setup_check.py
// result; POST /api/health/setup runs setup_check.py (look only) in the background, POST /api/health/baseline is
// checkall --save. Home shows a red banner when the picture check finds a NEW problem (see healthBanner).
function healthCount(p){const n=p&&(p.status==="new"||p.status==="broken")?(p.new||0)+(p.broken||[]).length:0; $("#healthn").textContent=n||""; return n}
function pictureCard(p){
  const rows=(list,fmt)=>list.length?`<ul class="hlist">${list.map(r=>`<li>${fmt(r)}</li>`).join("")}</ul>`:"";
  if(p.status==="error") return `<div class="hstate bad">${ic("alert",18)}<div><b>The picture check couldn't run.</b> ${esc(p.error)}</div></div>`;
  const base=p.baseline, vids=Object.keys(p.changes);
  let state;
  if(p.status==="broken") state=`<div class="hstate bad">${ic("alert",18)}<div><b>${p.broken.length} plan.json file${p.broken.length>1?"s":""} can't be read.</b>
      Fix ${p.broken.length>1?"them":"it"} first: the check skips ${p.broken.length>1?"them":"it"}.${rows(p.broken,r=>`<a class="w" href="#${esc(r.name)}">${esc(r.name)}</a><small>${esc(r.error)}</small>`)}</div></div>`;
  else if(p.status==="new") state=`<div class="hstate bad">${ic("alert",18)}<div><b>${p.new} new picture problem${p.new>1?"s":""}</b> in
      ${vids.filter(n=>p.changes[n].new.length).length} finished video${vids.filter(n=>p.changes[n].new.length).length>1?"s":""}: a line now names something its beat doesn't show.
      This usually comes from a word added to <code>bounce/core/picture_words.json</code>. Narrow the word, give it broader evidence, or waive it on the beat (<code>"not_shown"</code>).</div></div>`;
  else if(p.status==="nobase") state=`<div class="hstate warn">${ic("alert",18)}<div><b>No baseline yet.</b> Save one so later changes show up here.
      Right now: ${p.totals.missing} known picture problem${p.totals.missing===1?"":"s"} across ${p.videos} videos (old staging nobody is going to fix is normal).</div></div>`;
  else if(p.status==="changed") state=`<div class="hstate warn">${ic("check",18)}<div><b>Nothing broke, but things changed since the baseline</b>
      (${[p.fixed?p.fixed+" fixed":"",p.added.length?p.added.length+" new video"+(p.added.length>1?"s":""):"",p.removed.length?p.removed.length+" gone":""].filter(Boolean).join(", ")||"waivers changed"}).
      If that's what you meant, accept it as the new baseline.</div></div>`;
  else state=`<div class="hstate ok">${ic("check",18)}<div><b>All good.</b> Every video stages exactly what it staged at the baseline.</div></div>`;
  const detail=vids.map(n=>{const c=p.changes[n];return `<li><a class="w" href="#${esc(n)}">${esc(n)}</a><div style="flex-basis:100%">
      ${c.new.map(([b,w,need])=>`<div style="color:var(--bad)">NEW: beat ${b} says <b>&ldquo;${esc(w)}&rdquo;</b> but stages none of: ${esc(Array.isArray(need)?need.join(", "):need)}</div>`).join("")}
      ${c.fixed.length?`<div style="color:var(--ok)">${c.fixed.length} fixed: <small>${c.fixed.map(([b,w])=>`beat ${b} &ldquo;${esc(w)}&rdquo;`).join(", ")}</small></div>`:""}
      ${c.waived_new.length?`<div>${c.waived_new.length} now waived: <small>${c.waived_new.map(([b,w,why])=>`<span title="${esc(why)}">beat ${b} &ldquo;${esc(w)}&rdquo;</span>`).join(", ")}</small></div>`:""}
      ${c.waived_gone.length?`<div>${c.waived_gone.length} waiver${c.waived_gone.length>1?"s":""} gone: <small>${c.waived_gone.map(([b,w])=>`beat ${b} &ldquo;${esc(w)}&rdquo;`).join(", ")}</small></div>`:""}</div></li>`}).join("")
    +p.added.map(a=>`<li><a class="w" href="#${esc(a.name)}">${esc(a.name)}</a><small>new video, not in the baseline yet: ${a.missing} problem${a.missing===1?"":"s"}, ${a.waived} waiver${a.waived===1?"":"s"}</small></li>`).join("")
    +p.removed.map(n=>`<li><span class="w">${esc(n)}</span><small>in the baseline, but it has no plan.json now</small></li>`).join("");
  const canSave=p.status==="nobase"||p.status==="changed";
  return `${state}${detail?`<ul class="hlist">${detail}</ul>`:""}
    <p class="note" style="margin:12px 0 0">${p.videos} staged videos, ${p.beats} beats &middot; <code>picture_words.json</code>: ${p.vocab.entries} entries
      ${base?`&middot; baseline saved ${esc(ago(base.saved))}${base.vocab_changed?` with ${base.entries} entries (the word list changed since)`:""}`:""}
      &middot; known and left as they are: ${p.totals.missing} problem${p.totals.missing===1?"":"s"}, ${p.totals.waived} waiver${p.totals.waived===1?"":"s"}</p>
    ${canSave?`<p style="margin:12px 0 0"><button id="hbase" class="sm">${p.status==="nobase"?"Save the baseline":"Accept as the new baseline"}</button> <span id="hbmsg" class="note" role="status"></span></p>`:""}`;
}
function setupCard(s){
  const L=s.last, LV={ok:["check","OK"],missing:["alert","Missing"],optional:["arrow","Optional"]};
  const btn=`<button id="hsetup" class="sm${L?" ghost":""}" ${s.running?"disabled":""}>${s.running?"Checking...":L?"Check again":"Run the check"}</button>`;
  if(!L) return `<p class="note">Looks for Python and its packages, FFmpeg, Blender, the voice and the optional extras. It only looks: nothing
    is installed or changed. It starts Blender once, so it takes a few seconds.</p><p style="margin:10px 0 0">${btn}</p>`;
  const miss=L.items.filter(i=>i.level==="missing");
  const state=miss.length?`<div class="hstate bad">${ic("alert",18)}<div><b>${miss.length} thing${miss.length>1?"s":""} to fix</b> before everything works. Each one says how.</div></div>`
    :L.code&&!L.items.length?`<div class="hstate bad">${ic("alert",18)}<div><b>The check didn't finish.</b><pre style="white-space:pre-wrap;margin:6px 0 0">${esc(L.output||"")}</pre></div></div>`
    :`<div class="hstate ok">${ic("check",18)}<div><b>Ready.</b> Everything a video needs is on this computer.</div></div>`;
  return `${state}<ul class="hlist">${L.items.map(i=>`<li><span class="lv ${i.level}">${ic(LV[i.level][0],15)}</span><span>${esc(i.text)}</span>
      ${i.fix?`<code class="fix">${esc(i.fix)}</code>`:""}</li>`).join("")}</ul>
    <p class="note" style="margin:12px 0 0">Checked ${esc(ago(L.at))} (${L.seconds} s). ${btn} ${miss.length?`To install what's missing, run <code>python setup_check.py --fix</code>.`:""}</p>`;
}
function movesCard(m){
  if(!m) return "";
  if(m.error) return `<div class="hstate bad">${ic("alert",18)}<div><b>The Moves check couldn't run.</b> ${esc(m.error)}</div></div>`;
  const gaps=Object.entries(m.gaps||{}).filter(([,v])=>v.length);
  if(!gaps.length) return `<div class="hstate ok">${ic("check",18)}<div><b>All described.</b> Every verb, beat / plan / shot / creature key and look the engine reads is on the Moves page.</div></div>`;
  return `<div class="hstate warn">${ic("alert",18)}<div><b>${gaps.reduce((n,[,v])=>n+v.length,0)} thing${gaps.reduce((n,[,v])=>n+v.length,0)>1?"s":""} the engine reads but the Moves page doesn't describe.</b>
    Add ${gaps.reduce((n,[,v])=>n+v.length,0)>1?"them":"it"} to <code>tools/moves.py</code>.</div></div>
    <ul class="hlist">${gaps.map(([k,v])=>`<li><span class="w">${esc(k)}</span><small>${v.map(x=>`<code>${esc(x)}</code>`).join(" ")}</small></li>`).join("")}</ul>`;
}
async function showHealth(){
  S.current=null; setNav("health"); renderList(false);
  const head=`<div class="phead"><div><h1>Health</h1><p class="sub">Checks that keep your finished videos safe and this computer ready to make new ones.</p></div></div>`;
  if(!$("#main").querySelector(".hcard")) $("#main").innerHTML=`<div class="page">${head}<p class="note">Checking every video...</p></div>`;
  let h; try{h=await (await fetch("/api/health")).json()}catch(e){h=null}
  if(location.hash!=="#@health") return;
  if(!h){$("#main").innerHTML=`<div class="page">${head}<p class="note">The dashboard server didn't answer.</p></div>`; return}
  const p=h.picture, s=h.setup, miss=s.last?s.last.items.filter(i=>i.level==="missing").length:null;
  healthCount(p);
  const PW={ok:["ok","All good"],changed:["warn","Changed"],nobase:["warn","No baseline"],new:["bad","New problems"],broken:["bad","Can't read"],error:["bad","Didn't run"]}[p.status]||["warn","?"];
  const col=k=>k==="ok"?"var(--ok)":k==="bad"?"var(--bad)":"var(--warn)";
  $("#main").innerHTML=`<div class="page">${head}
    <div class="stats three">
      <div class="stat ${PW[0]==="bad"?"hot":""}"><div class="k">${ic("image",14)} Picture check</div><div class="v" style="color:${col(PW[0])}">${PW[1]}</div>
        <div class="s">${p.status==="new"?`${p.new} new since the baseline`:p.status==="error"?"see below":`${p.fixed||0} fixed since the baseline`}</div></div>
      <div class="stat"><div class="k">${ic("film",14)} Videos checked</div><div class="v">${p.videos??"-"}</div><div class="s">${p.beats??0} beats with a plan.json</div></div>
      <div class="stat ${miss?"hot":""}"><div class="k">${ic("cpu",14)} Computer</div><div class="v" style="color:${miss===null?"var(--dim)":col(miss?"bad":"ok")}">${s.running?"Checking...":miss===null?"Not checked":miss?miss+" missing":"Ready"}</div>
        <div class="s">${s.last?"checked "+esc(ago(s.last.at)):"run the check below"}</div></div></div>
    <div class="hcard"><h2>${ic("image",18)} Picture check</h2><p class="note" style="margin:0">Does every line still show what it says? The same check as
      <code>python make_video.py checkall</code>, run on every video against a saved baseline, so a new word in the picture list can't quietly break a finished video.</p>
      ${pictureCard(p)}</div>
    <div class="hcard"><h2>${ic("cpu",18)} Computer setup</h2>${setupCard(s)}</div>
    <div class="hcard"><h2>${ic("run",18)} Moves page</h2><p class="note" style="margin:0">Is everything the engine can read from a plan.json described on the
      Moves page? The same check as <code>python tools/moves.py --check</code>.</p>${movesCard(h.moves)}</div></div>`;
  const hs=$("#hsetup"); if(hs) hs.onclick=async()=>{hs.disabled=true; hs.textContent="Checking...";
    await fetch("/api/health/setup",{method:"POST",headers:{"X-Dashboard":"1"}}); showHealth()};
  const hb=$("#hbase"); if(hb) hb.onclick=async()=>{
    if(!confirm("Record today's picture check as the baseline?\n\nFrom now on, only changes after this point show up here.")) return;
    hb.disabled=true; const r=await (await fetch("/api/health/baseline",{method:"POST",headers:{"X-Dashboard":"1"}})).json();
    if(r.error){$("#hbmsg").innerHTML=`<b style="color:var(--bad)">Not saved: ${esc(r.error)}</b>`; hb.disabled=false; return}
    showHealth()};
  clearTimeout(S.pollT);
  if(s.running) S.pollT=setTimeout(()=>whenIdle("health",()=>{if(location.hash==="#@health") showHealth()}),2000);
}
async function healthBanner(){                        // Home: a red banner when the picture check finds a NEW problem
  let h; try{h=await (await fetch("/api/health")).json()}catch(e){return}
  const p=h.picture, n=healthCount(p), page=$("#main .page");
  if(location.hash.replace("#","")||!page||page.querySelector(".hbanner")||!n) return;
  page.insertAdjacentHTML("afterbegin",`<a class="hbanner" href="#@health">${ic("alert",18)}${p.status==="broken"?`${p.broken.length} plan.json can't be read.`
    :`${p.new} new picture problem${p.new>1?"s":""} in finished videos.`}<span>A line now names something its beat doesn't show. See Health.</span></a>`);
}

export {showHealth, healthBanner};
