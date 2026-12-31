// The Moves page: every plan.json verb, pose, loop, face, shot option and beat key (tools/moves.py). The only place
// faces and poses are shown (Assets sends its old links here); a pose's pictures can be redrawn from its card.

import {S, $, esc, ic, setNav} from "./core.js";
import {renderList} from "./list.js";
import {openLb} from "./lightbox.js";

// ------------------------------------------------ moves: every plan.json action, pose, shot option (tools/moves.py)
// The names come from the engine's code, the examples from the videos' own plan.json files. Search runs over every
// tab at once; the copy button puts an example on the clipboard, ready to paste into a beat's "do" list.
let mvData=null, mvTab="verbs", mvQ="", faceStyle="";   // faceStyle: a face set / character's own faces ("" = shared)
const MVT={verbs:"Verbs",poses:"Poses",loops:"Loops",faces:"Faces",shots:"Shots",beat:"Beat keys",creatures:"Creatures",looks:"Looks"};
const jfmt=v=>Array.isArray(v)?`[${v.map(jfmt).join(", ")}]`:v&&typeof v==="object"?`{${Object.entries(v).map(([k,x])=>`${JSON.stringify(k)}: ${jfmt(x)}`).join(", ")}}`:JSON.stringify(v);
const mvOpts=s=>esc(s).replace(/&quot;(.*?)&quot;/g,'<code>"$1"</code>');
function mvUsed(x){return x.count?`${x.count} use${x.count>1?"s":""} &middot; ${x.videos.length} video${x.videos.length>1?"s":""}`:"not used yet"}
function mvEx(e,fallback){
  const j=e?e.json:fallback; if(!j) return "";
  return `<div class="mvex"><pre>${esc(jfmt(j))}</pre><button class="sm ghost" data-copy="${esc(jfmt(j))}" title="Copy">${ic("copy",12)}</button></div>
    ${e&&e.video?`<span class="src">from <a href="#${esc(e.video)}">${esc(e.video)}</a>, beat ${e.beat}</span>`:fallback?`<span class="src">a made-up example: no video uses this yet</span>`:""}`;
}
function mvCard(x,fallback){
  return `<div class="mvcard ${x.count===0?"unused":""}"><div class="mvh"><code>${esc(x.name)}</code><small>${x.count!=null?mvUsed(x):""}</small></div>
    ${x.what?`<p>${esc(x.what)}</p>`:`<p class="opt">No description yet.</p>`}${x.opts?`<p class="opt">${mvOpts(x.opts)}</p>`:""}${mvEx(x.example,fallback)}</div>`;
}
function mvSection(tab,q){
  const D=mvData, re=q&&new RegExp("(^|[^a-z0-9])"+q.replace(/[.*+?^${}()|[\]\\]/g,"\\$&"));   // from a word start: "hat" isn't "that"
  const hit=x=>!q||re.test([x.name.replace(/_/g," "),x.name,x.what||"",x.opts||"",x.group||"",x.example?jfmt(x.example.json):""].join(" ").toLowerCase());
  if(tab==="verbs"){
    return D.groups.map(g=>{const vs=D.verbs.filter(v=>v.group===g&&hit(v)); return vs.length?`<h3 class="mvgrp">${esc(g)}</h3>
      <div class="mvgrid">${vs.map(v=>mvCard(v,{who:"leo",do:v.name,at:"w0"})).join("")}</div>`:""}).join("");
  }
  if(tab==="poses"||tab==="faces"){
    const xs=D[tab].filter(hit); if(!xs.length) return "";
    const fs=tab==="faces"&&(D.face_styles||[]).find(s=>s.key===faceStyle);
    const pick=tab==="faces"&&D.face_styles&&D.face_styles.length&&!q?`<p class="note" style="margin:0 0 12px">Show the faces as drawn for
      <select id="mvfs"><option value="">everyone (the shared faces)</option>${D.face_styles.map(s=>`<option value="${esc(s.key)}" ${s.key===faceStyle?"selected":""}>${esc(s.label)}</option>`).join("")}</select>.
      Same names everywhere; a beat gets the character's own <code>faces/</code> first, then the plan's <code>"face_set"</code>, then the shared ones.</p>`:"";
    const nmiss=tab==="poses"?D.poses.filter(p=>!p.pic).length:0;
    const bar=q||tab!=="poses"?"":`<p class="note mvbar">Each pose is drawn by the engine on a stand-in character.
        ${nmiss?`<b>${nmiss}</b> ${nmiss>1?"have":"has"} no picture yet.`:`${ic("check",13)} Every pose has a picture.`}
        ${nmiss?`<button class="sm" data-drawmissing ${mvDrawing?"disabled":""}>${ic("redo",12)} ${mvDrawing==="*"?"Drawing...":"Draw missing pictures"}</button>`:""}</p>`;
    return bar+pick+`<div class="mvpics ${tab==="faces"?"small":""}">${xs.map(x=>{
      const j=tab==="poses"?(x.example?x.example.json:{who:"leo",do:"pose",at:"w0",pose:x.name}):{who:"leo",do:"face",at:"w0",face:x.name};
      const own=fs&&fs.pics[x.name], pic=own||x.pic;
      // a pose's picture is drawn by the engine (tools/asset_previews.py): Redraw it, one job at a time
      const rd=tab==="poses"?`<button class="sm ghost" data-redraw="${esc(x.name)}" title="Draw this pose's pictures again"
        ${mvDrawing?"disabled":""}>${ic("redo",12)} ${mvDrawing===x.name?"Drawing...":"Redraw"}</button>`:"";
      return `<div class="mvcard ${x.count?"":"unused"}" title="${esc(jfmt(j))}">${pic?`<img src="${esc(pic)}" loading="lazy"
          alt="${esc(x.name)}" data-zoom="${esc(x.name)}" title="Click to enlarge">`:`<div class="nopic">no picture yet</div>`}
        <code>${esc(x.name)}</code><small class="src">${fs&&!own?"not drawn in this style: uses the shared one":mvUsed(x)}</small>
        <div class="mvbtns"><button class="sm ghost" data-copy="${esc(jfmt(j))}">${ic("copy",12)} Copy</button>${rd}</div></div>`}).join("")}</div>`;
  }
  if(tab==="loops") return (xs=>xs.length?`<div class="mvgrid">${xs.map(x=>mvCard(x,{who:"leo",do:"loop",at:"w0",kind:x.name,until:"w6"})).join("")}</div>`:"")(D.loops.filter(hit));
  if(tab==="shots") return (xs=>xs.length?`<p class="note" style="margin:0 0 12px">A beat's <code>"shots"</code> list. Leave it out for automatic coverage:
      a cut every 2.2 s or less, varied sizes and angles, following walkers, a low kick on every fall and a punch-in on reactions.</p>
    <div class="mvgrid">${xs.map(x=>mvCard(x)).join("")}</div>`:"")(D.shots.filter(hit));
  if(tab==="looks") return (xs=>xs.length?`<p class="note" style="margin:0 0 12px">A beat's <code>"look"</code>: the lighting.
      Leave it out and the beat gets its set's own look (listed on each card). Counts are beats that ask for it by name.</p>
    <div class="mvgrid">${xs.map(x=>mvCard(x)).join("")}</div>`:"")(D.looks.filter(hit));
  if(tab==="creatures"){
    const ck=D.creature.filter(hit), st=D.styles.filter(hit);
    return (ck.length?`<h3 class="mvgrp">In a creature (a beat's <code>"turkeys"</code> list)</h3><div class="mvgrid">${ck.map(x=>mvCard(x)).join("")}</div>`:"")
      +(st.length?`<h3 class="mvgrp">Creature styles with keys of their own</h3><p class="note" style="margin:0 0 12px">Every other creature is on Assets &gt; Creatures.</p>
        <div class="mvgrid">${st.map(x=>mvCard(x,{id:"c1",style:x.name,at:[0,0,0]})).join("")}</div>`:"");
  }
  const bk=D.beat.filter(hit), top=D.top.filter(hit);
  return (bk.length?`<h3 class="mvgrp">In each beat</h3><div class="mvgrid">${bk.map(x=>mvCard(x)).join("")}</div>`:"")
    +(top.length?`<h3 class="mvgrp">At the plan's top level</h3><div class="mvgrid">${top.map(x=>mvCard(x)).join("")}</div>`:"");
}
function renderMoves(){
  const box=$("#mvbody"); if(!box) return;
  const q=mvQ.trim().toLowerCase();
  if(!q) box.innerHTML=mvSection(mvTab,"").replace(/<h3 /g,'<h3 aria-level="2" ');   // no <h2> over one tab
  else box.innerHTML=Object.keys(MVT).map(t=>{const h=mvSection(t,q); return h?`<h2 style="margin:0 0 12px">${MVT[t]}</h2>${h}`:""}).join("")
    ||`<p class="note">Nothing matches &ldquo;${esc(mvQ.trim())}&rdquo;.</p>`;
  const fsel=box.querySelector("#mvfs"); if(fsel) fsel.onchange=e=>{faceStyle=e.target.value; renderMoves()};
  box.querySelectorAll("img[data-zoom]").forEach(im=>im.onclick=()=>{       // enlarge (a pose: full body + close-up)
    const isPose=!im.closest(".mvpics.small"), x=isPose&&mvData.poses.find(p=>p.name===im.dataset.zoom);
    const pics=x&&x.pics&&x.pics.length?x.pics:[im.getAttribute("src")];    // a face: the style shown
    S.gallery=pics; S.caps=pics.map((_,k)=>im.dataset.zoom+(isPose?(k?" - close-up":" - full body"):"")); openLb(0)});
  const draw=async(name)=>{                  // one pose (Redraw), or name null = every pose with no picture yet
    let r;
    try{r=await (await fetch("/api/previews",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},
      body:JSON.stringify(name?{kind:"poses",name}:{kind:"poses"})})).json()}
    catch(e){return alert("Couldn't start drawing: "+e)}
    if(r.error) return alert(r.error);
    mvDrawing=name||"*"; renderMoves(); pollDrawing()};
  box.querySelectorAll("[data-redraw]").forEach(b=>b.onclick=()=>draw(b.dataset.redraw));
  box.querySelectorAll("[data-drawmissing]").forEach(b=>b.onclick=()=>draw(null));
  // "Copied" stays on the button until you copy another one (#25), not for a second
  const cps=[...box.querySelectorAll("[data-copy]")];
  cps.forEach(b=>{b.dataset.was=b.innerHTML; b.onclick=async()=>{
    try{await navigator.clipboard.writeText(b.dataset.copy); cps.forEach(x=>{x.innerHTML=x.dataset.was});
      b.innerHTML=ic("check",12)+(b.dataset.was.includes("Copy")?" Copied":"")}
    catch(e){prompt("Copy this:",b.dataset.copy)}}});
}
// a Redraw in progress (the pose's name), polled like the Assets page's drawing job; when it ends, reload the pictures
let mvDrawing=null, mvPollT=null;
async function pollDrawing(){
  clearTimeout(mvPollT);
  let s;
  try{s=await (await fetch("/api/previews")).json()}catch(e){s={running:false}}
  if(s.running){mvPollT=setTimeout(pollDrawing,2500); return}
  mvDrawing=null; mvData=null;
  if(location.hash.startsWith("#@moves")){const q=mvQ; await showMoves(mvTab); if(q){mvQ=q; $("#mvq").value=q; renderMoves()}}
}
async function showMoves(tab){
  S.current=null; setNav("moves"); renderList(false);
  if(tab&&MVT[tab]){mvTab=tab; mvQ=""}
  mvData=mvData||await (await fetch("/api/moves")).json();
  if(!location.hash.startsWith("#@moves")) return;
  const D=mvData, n={verbs:D.verbs.length,poses:D.poses.length,loops:D.loops.length,faces:D.faces.length,shots:D.shots.length,beat:D.beat.length+D.top.length,
    creatures:D.creature.length+D.styles.length,looks:D.looks.length};
  const gaps=Object.entries(D.undocumented||{}).filter(([,v])=>v.length);
  $("#main").innerHTML=`<div class="page"><div class="phead"><div><h1>Moves</h1>
      <p class="sub">Everything a plan.json beat can ask for, each with a real line from your videos. ${esc(D.timing)}</p></div></div>
    ${gaps.length?`<div class="hstate warn" style="margin:0 0 12px">${ic("alert",18)}<div><b>The engine reads things this page doesn't describe yet:</b>
      ${gaps.map(([k,v])=>`${esc(k)}: ${v.map(x=>`<code>${esc(x)}</code>`).join(", ")}`).join("; ")}. Describe them in <code>tools/moves.py</code>.</div></div>`:""}
    <div class="tbar"><div class="seg">${Object.entries(MVT).map(([k,l])=>`<a href="#@moves/${k}" class="${k===mvTab&&!mvQ.trim()?"on":""}">${l} <span class="n">${n[k]}</span></a>`).join("")}</div>
      <span class="grow"></span>
      <div class="isearch">${ic("search",15)}<input type="search" id="mvq" placeholder="Search moves, e.g. sit, hat, fall" value="${esc(mvQ)}" spellcheck="false"></div></div>
    <div id="mvbody"></div></div>`;
  renderMoves();
  $("#main").querySelectorAll(".tbar .seg a").forEach(a=>a.onclick=()=>{mvQ=""});
  $("#mvq").oninput=e=>{mvQ=e.target.value; renderMoves();
    $("#main").querySelectorAll(".tbar .seg a").forEach(a=>a.classList.toggle("on",!mvQ.trim()&&a.getAttribute("href")==="#@moves/"+mvTab))};
}

export {showMoves};
