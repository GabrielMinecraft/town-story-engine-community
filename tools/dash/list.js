// The video list (kept fresh from /api/videos), video cards, the Videos page and the find box.

import {S, $, esc, store, ic, setNav} from "./core.js";
import {newVideoHtml, wireNewVideo} from "./manage.js";

// ------------------------------------------------ videos: the list (kept fresh), cards, the Videos page, find box
const VF={"":"All", progress:"In progress", uploaded:"Uploaded"};
let vidF=store.get("videoFilter")??(store.get("hideUploaded")==="1"?"progress":"");
const inF=(v,f)=>!f||(f==="uploaded")===!!v.uploaded;
// a ledger title is '"Title" - the hook...': the quoted part is the video's name on the cards
const splitTitle=t=>{const m=/^\s*"([^"]+)"\s*[-–—]+\s*([\s\S]*)$/.exec(t||""); return m?[m[1],m[2]]:["",t||""]};
const titleOf=v=>splitTitle(v.title)[0]||v.name;
const shortDate=d=>{const m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(d||""); return m?new Date(+m[1],m[2]-1,+m[3]).toLocaleDateString(undefined,{month:"short",day:"numeric"}):(d||"")};
const posterHtml=v=>v&&v.thumb?`<img class="poster" loading="lazy" src="${v.thumb}" alt="">`:`<div class="poster ph">${ic("film",22)}</div>`;
let lastVids="";
async function loadList(){
  let t; try{t=await (await fetch("/api/videos")).text()}catch(e){return}
  const changed=t!==lastVids; lastVids=t; if(changed) S.VIDS=JSON.parse(t);
  renderList(changed);
}
function renderList(repaint=true){
  S.shown=S.VIDS.filter(v=>inF(v,vidF)||v.name===S.current);           // J / K step through these
  $("#navl").classList.toggle("busy",S.VIDS.some(v=>v.rendering));
  if(repaint&&$("#vgrid")) renderVideoGrid();
}
// the Videos page grid: "All" (with no search) shows two groups, in progress first; a filter or a search shows one grid
let vidQ="";
function renderVideoGrid(){
  const q=vidQ.toLowerCase().trim(), hit=v=>!q||[v.name,v.title,v.status,v.stage].join(" ").toLowerCase().includes(q);
  const L=S.VIDS.filter(v=>inF(v,vidF)&&hit(v)), grid=a=>`<div class="vgridc">${a.map(vcard).join("")}</div>`;
  let h;
  if(!L.length) h=`<p class="note">${q?"No video matches the search.":"No videos here."}</p>`;
  else if(vidF||q) h=grid(L);
  else{const p=L.filter(v=>!v.uploaded), u=L.filter(v=>v.uploaded);
    h=(p.length?`<div class="vgroup"><div class="h2">In progress <span class="n">${p.length}</span></div>${grid(p)}</div>`:"")
     +(u.length?`<div class="vgroup"><div class="h2">Uploaded <span class="n">${u.length}</span></div>${grid(u)}</div>`:"")}
  $("#vgrid").innerHTML=h;
}
function vcard(v){
  const st=v.uploaded?`<span class="vok">${ic("check",13)} Uploaded</span>${v.date?" &middot; "+esc(shortDate(v.date)):""}`
    :`<span class="vst">${esc(v.stage)}</span>${v.status?" &middot; "+esc(v.status):""}`;
  return `<a class="vc" href="#${esc(v.name)}" title="${esc(v.title||v.name)}"><div class="pw">${posterHtml(v)}
    <div class="badges">${v.rendering?`<span class="tag rend">${ic("spin",12)} rendering</span>`:""}${v.open_notes?`<span class="tag nn">${ic("pencil",12)} ${v.open_notes} note${v.open_notes>1?"s":""}</span>`:""}</div>
    <div class="steps">${v.stages.map(s=>`<i class="${s.done?"on":""}" title="${esc(s.label)}${s.done?" (done)":""}"></i>`).join("")}</div></div>
    <div class="vt">${esc(titleOf(v))}</div><div class="vn">${esc(v.name)}</div><div class="vs">${st}</div></a>`;
}
function showVideos(f){
  S.current=null; setNav("videos");
  if(f!==undefined){vidF=f in VF?f:""; store.set("videoFilter",vidF)}
  const cnt=k=>S.VIDS.filter(v=>inF(v,k)).length, np=cnt("progress");
  $("#main").innerHTML=`<div class="page"><div class="phead"><div><h1>Videos</h1>
      <p class="sub"><b>${S.VIDS.length}</b> video${S.VIDS.length===1?"":"s"}: <b>${np}</b> in progress, <b>${S.VIDS.length-np}</b> uploaded.
      Newest changes first; the bar on each one shows its stages.</p></div><div class="grow"></div>
      <div class="pacts"><button id="vnew" aria-expanded="false" aria-controls="vnewf">${ic("plus",15)} New video</button></div></div>
    <section class="iform" id="vnewf" hidden><h3 class="wic"><span class="sic">${ic("film",16)}</span>New video</h3>${newVideoHtml("v",null,"")}
      <p class="note" style="margin:6px 0 0">To start one from an idea, use <b>Start a video</b> on its card on the <a href="#@ideas">Ideas</a> page.</p></section>
    <div class="tbar"><div class="seg">${Object.entries(VF).map(([k,l])=>`<a href="#@videos/${k||"all"}" class="${k===vidF?"on":""}">${l} <span class="n">${cnt(k)}</span></a>`).join("")}</div>
      <span class="grow"></span>
      <div class="isearch">${ic("search",15)}<input type="search" id="vq" placeholder="Search videos" value="${esc(vidQ)}" spellcheck="false"></div></div>
    <div id="vgrid"></div></div>`;
  $("#vq").oninput=e=>{vidQ=e.target.value; renderVideoGrid()};
  const nf=on=>{$("#vnewf").hidden=!on; $("#vnew").setAttribute("aria-expanded",String(on)); if(on) $("#vnvname").focus()};
  $("#vnew").onclick=()=>nf($("#vnewf").hidden);
  wireNewVideo("v",null,()=>nf(false));
  renderList(true);
}
// the find box: type part of a name, title or status; arrows + Enter, or click
let findHits=[], findSel=0;
function findRender(){
  const q=$("#lq").value.toLowerCase().trim(), box=$("#findres");
  if(!q){box.classList.remove("open"); return}
  findHits=S.VIDS.filter(v=>[v.name,v.title,v.status,v.stage].join(" ").toLowerCase().includes(q)).slice(0,8);
  findSel=Math.max(0,Math.min(findSel,findHits.length-1));
  box.innerHTML=findHits.map((v,i)=>`<div class="fr ${i===findSel?"on":""}" data-n="${esc(v.name)}">${posterHtml(v)}
      <div style="min-width:0"><b>${esc(titleOf(v))}</b><small>${esc(v.name)} &middot; ${v.uploaded?"uploaded":esc(v.stage)}</small></div></div>`).join("")
    ||`<p class="note" style="padding:8px 10px;margin:0">No video matches.</p>`;
  box.classList.add("open");
  box.querySelectorAll(".fr").forEach(el=>el.onmousedown=e=>{e.preventDefault(); findGo(el.dataset.n)});
}
function findGo(n){location.hash=n; $("#lq").value=""; findRender(); $("#lq").blur()}
$("#lq").oninput=()=>{findSel=0; findRender()};
$("#lq").onfocus=findRender;
$("#lq").onblur=()=>$("#findres").classList.remove("open");
$("#lq").onkeydown=e=>{
  if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault(); findSel+=e.key==="ArrowDown"?1:-1; findRender()}
  else if(e.key==="Enter"&&findHits[findSel]&&$("#lq").value.trim()) findGo(findHits[findSel].name)};

export {splitTitle, titleOf, posterHtml, loadList, renderList, vcard, showVideos};
