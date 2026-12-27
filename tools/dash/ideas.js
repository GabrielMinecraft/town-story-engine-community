// The Ideas page: the ideas backlog (tools/ideas.py, my-notes/ideas.json).

import {S, $, esc, store, ic, setNav} from "./core.js";
import {loadList} from "./list.js";
import {flash} from "./video.js";
import {slug, newVideoHtml, wireNewVideo} from "./manage.js";

// ------------------------------------------------ ideas
// "All" groups them by status (up next first; dropped folded away); a status chip shows just that one.
// List view (the default): one compact row per idea, a click opens its full card under the row. Cards: the old grid.
let ideaQ="", ideaForm=false, ideaDropOpen=false, ideaData=null;
let ideaView=store.get("ideaView")||"list", ideaSort=store.get("ideaSort")||"new";
const ideaOpen=new Set();
const ISORT={new:["Newest",(a,b)=>b.id-a.id],old:["Oldest",(a,b)=>a.id-b.id],
  az:["Title A-Z",(a,b)=>a.title.localeCompare(b.title,undefined,{sensitivity:"base"})],
  rep:["Repeats first",(a,b)=>(b.similar||[]).length-(a.similar||[]).length||b.id-a.id]};
const IST=["next","maybe","new","used","dropped"], ISTL={next:"Up next",maybe:"Maybe",new:"New",used:"Used",dropped:"Dropped"};
async function ideaPost(body,full){
  const r=await fetch("/api/ideas",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)});
  if(!r.ok) return alert("Could not save: "+await r.text());
  ideaData=await r.json(); if(full) showIdeas(ideaData); else renderIdeas();
}
async function showIdeas(data){
  S.current=null; setNav("ideas"); if(!data) loadList();
  data=ideaData=data||await (await fetch("/api/ideas")).json();
  if(!location.hash.startsWith("#@ideas")) return;            // moved on while loading
  const nNext=data.ideas.filter(i=>i.status==="next").length;
  $("#main").innerHTML=`<div class="page"><div class="phead"><div><h1>Ideas</h1>
      <p class="sub"><b>${data.ideas.length}</b> idea${data.ideas.length===1?"":"s"}, <b>${nNext}</b> up next. Each is checked against your
      videos and the other ideas, so repeats stand out.</p></div><div class="grow"></div>
      <div class="pacts"><button id="inew">${ic("plus",15)} New idea</button></div></div>
    <section id="iform" class="iform" ${ideaForm||!data.ideas.length?"":"hidden"}><h3 class="wic"><span class="sic">${ic("bulb",16)}</span>New idea</h3><div class="idea-form">
      <input id="it" placeholder="Title, e.g. Lost Socks"><input id="ir" placeholder="The rule: In this town, ...">
      <textarea id="in" rows="3" placeholder="Notes: loophole, hook, who's in danger, ending..."></textarea>
      <span class="trow" style="margin:0"><button id="iadd">Add idea</button><button id="icancel" class="ghost">Cancel</button></span></div></section>
    <div class="tbar"><div class="seg" id="itabs"></div><span class="grow"></span>
      <select id="isort" class="isort" title="Order inside each group">${Object.entries(ISORT).map(([k,v])=>`<option value="${k}" ${k===ideaSort?"selected":""}>${v[0]}</option>`).join("")}</select>
      <div class="seg iview-seg" id="iviews">${[["list","list","List: one row each"],["cards","grid","Cards: everything shown"]].map(([k,icn,t])=>
        `<a href="#" data-v="${k}" class="${k===ideaView?"on":""}" title="${t}">${ic(icn,15)}</a>`).join("")}</div>
      <div class="isearch">${ic("search",15)}<input type="search" id="iq" placeholder="Search ideas" value="${esc(ideaQ)}" spellcheck="false"></div></div>
    <div id="ilist"></div></div>`;
  const form=on=>{ideaForm=on; $("#iform").hidden=!on; if(on) $("#it").focus()};
  $("#inew").onclick=()=>form(true); $("#icancel").onclick=()=>form(false);
  $("#iadd").onclick=()=>{const t=$("#it").value.trim(); if(!t) return $("#it").focus(); ideaForm=false;
    ideaPost({action:"add",title:t,rule:$("#ir").value,notes:$("#in").value},true)};
  $("#iq").oninput=e=>{ideaQ=e.target.value; renderIdeas()};
  $("#isort").onchange=e=>{ideaSort=e.target.value; store.set("ideaSort",ideaSort); renderIdeas()};
  $("#iviews").querySelectorAll("[data-v]").forEach(a=>a.onclick=e=>{e.preventDefault(); ideaView=a.dataset.v; store.set("ideaView",ideaView);
    $("#iviews").querySelectorAll("[data-v]").forEach(x=>x.classList.toggle("on",x===a)); renderIdeas()});
  renderIdeas();
  if(S.ideaJump){
    const id=S.ideaJump; S.ideaJump=null;
    requestAnimationFrame(()=>ideaShow(id));
  }
}
// scroll to an idea and flash it: opens the dropped group and (list view) its row
function ideaShow(id){
  if(ideaView==="list"&&!ideaOpen.has(+id)){ideaOpen.add(+id); renderIdeas()}
  const t=document.getElementById("idea-"+id); if(!t) return;
  const d=t.closest("details"); if(d&&!d.open){d.open=true; ideaDropOpen=true}
  flash(t,"center");
}
function ideaRow(i,statuses){
  const sim=(i.similar||[]).length, refs=(i.refs||[]).length, open=ideaOpen.has(i.id);
  return `<div class="irw st-${i.status}${open?" open":""}" id="idea-${i.id}">
    <div class="irow" data-row="${i.id}" tabindex="0" role="button" aria-expanded="${open}">
      <i class="sdot st-${i.status}"></i><span class="iid">#${i.id}</span>
      <span class="it" title="${esc(i.rule||i.title)}"><b>${esc(i.title)}</b>${i.rule?`<span>${esc(i.rule)}</span>`:""}</span>
      <span class="iflags">${sim?`<span class="rep" title="Might repeat ${sim} other${sim===1?"":"s"}">${ic("alert",12)} ${sim}</span>`:""}
        ${refs?`<span title="${refs} look-alike${refs===1?"":"s"} online">${ic("ext",12)} ${refs}</span>`:""}
        ${i.video?`<span class="made" title="Made as ${esc(i.video)}">${ic("film",12)}</span>`:""}</span>
      <span class="idate">${esc(i.created||"")}</span>
      <select class="stsel st-${i.status}" data-st="${i.id}" title="Status">${statuses.map(s=>`<option value="${s}" ${s===i.status?"selected":""}>${ISTL[s]||s}</option>`).join("")}</select>
      <span class="chev">${ic("chevr",14)}</span></div>
    ${open?ideaCard(i,statuses,true):""}</div>`;
}
function ideaCard(i,statuses,inRow){
  const sim=i.similar||[], yt="https://www.youtube.com/results?search_query="+encodeURIComponent('"in this town" '+(i.rule||i.title).replace(/^in this (town|world),?\s*/i,""));
  return `<article class="idea st-${i.status}"${inRow?"":` id="idea-${i.id}"`}>
    <div class="ih">${inRow?`<span class="grow"></span>`:`<span class="iid">#${i.id}</span><h3>${esc(i.title)}</h3><span class="grow"></span>
      <select class="stsel st-${i.status}" data-st="${i.id}" title="Status">${statuses.map(s=>`<option value="${s}" ${s===i.status?"selected":""}>${ISTL[s]||s}</option>`).join("")}</select>`}
      <button class="sm ghost ib" data-edit="${i.id}" title="Edit title, rule and notes">${ic("pencil",14)}</button>
      <button class="sm ghost ib" data-del="${i.id}" title="Delete">${ic("trash",14)}</button></div>
    <div class="iview" id="iview-${i.id}">${i.rule?`<p class="rule">${esc(i.rule)}</p>`:""}
      ${i.notes?`<div class="inotes">${esc(i.notes)}</div><a href="#" class="imore" hidden>Show more</a>`:""}</div>
    <div class="idea-form iedit" id="iedit-${i.id}" style="display:none">
      <input data-et="${i.id}" value="${esc(i.title)}" placeholder="Title">
      <input data-er="${i.id}" value="${esc(i.rule||"")}" placeholder="The rule: In this town, ...">
      <textarea data-en="${i.id}" rows="5" placeholder="Notes: loophole, hook, who's in danger, ending...">${esc(i.notes||"")}</textarea>
      <span class="trow" style="margin:0"><button class="sm" data-esave="${i.id}">Save</button><button class="sm ghost" data-ecancel="${i.id}">Cancel</button></span></div>
    ${sim.length?`<div class="sim">${ic("alert",13)}<span>Might repeat ${sim.map(s=>s.kind==="video"
      ?`<a href="#${esc(s.name)}" title="both mention: ${esc(s.shared.join(", "))}">the video ${esc(s.name)}</a>`
      :`<a href="#" data-goto="${s.id}" title="both mention: ${esc(s.shared.join(", "))}">${esc(s.name)}</a>${s.status==="dropped"?" (dropped)":""}`).join(", ")}</span></div>`:""}
    ${(i.refs||[]).length?`<div class="refs"><span>Look-alikes online:</span>${i.refs.map(r=>`<span class="ref"><a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.title||r.url)}</a><button class="x" data-unref="${i.id}" data-url="${esc(r.url)}" title="Remove">${ic("x",11)}</button></span>`).join("")}</div>`:""}
    ${!i.video&&i.status!=="dropped"?`<details class="istart" data-istart="${i.id}"><summary>${ic("film",13)} Start a video</summary>${newVideoHtml("i"+i.id,i.id,slug(i.title))}</details>`:""}
    <div class="ifoot"><span>${esc(i.created)} &middot; ${i.source==="you"?"your idea":"pitched by the assistant"}${i.video?` &middot; made as <a href="#${esc(i.video)}">${esc(i.video)}</a>`:""}</span>
      <span class="grow"></span>
      <details class="addref"><summary>Cross-reference</summary><div class="refform">
        <a class="yt" target="_blank" rel="noopener noreferrer" href="${yt}">Search YouTube ${ic("ext",12)}</a>
        <input data-ru="${i.id}" placeholder="Paste a look-alike link (https://...)"><input data-rt="${i.id}" placeholder="What it does (optional)">
        <button class="sm" data-addref="${i.id}">Add</button></div></details></div>
  </article>`;
}
function renderIdeas(){
  const data=ideaData, box=$("#ilist"); if(!data||!box) return;
  const sts=IST.filter(s=>data.statuses.includes(s)).concat(data.statuses.filter(s=>!IST.includes(s)));
  const q=ideaQ.toLowerCase().trim(), pool=data.ideas.filter(i=>!q||["#"+i.id,i.title,i.rule,i.notes,i.video].join(" ").toLowerCase().includes(q));
  $("#itabs").innerHTML=["",...sts].map(s=>`<a href="#@ideas/${s||"all"}" data-f="${s}" class="${s===S.ideaF?"on":""}">${s?`<i class="sdot st-${s}"></i>`:""}${s?ISTL[s]||s:"All"}
    <span class="n">${(s?pool.filter(i=>i.status===s):pool).length}</span></a>`).join("");
  const grid=L=>{L=[...L].sort((ISORT[ideaSort]||ISORT.new)[1]);
    return ideaView==="list"?`<div class="ilist">${L.map(i=>ideaRow(i,data.statuses)).join("")}</div>`
      :`<div class="igrid">${L.map(i=>ideaCard(i,data.statuses)).join("")}</div>`};
  const none=`<p class="note">${q?"No idea matches the search.":"No ideas here yet. Add one, or ask the assistant for pitches; it saves them here."}</p>`;
  box.innerHTML=S.ideaF?(pool.some(i=>i.status===S.ideaF)?grid(pool.filter(i=>i.status===S.ideaF)):none)
    :sts.map(s=>{const L=pool.filter(i=>i.status===s); if(!L.length) return "";
      const head=`<i class="sdot st-${s}"></i>${ISTL[s]||s} <span class="n">${L.length}</span>`;
      return s==="dropped"&&!q?`<details class="igroup" id="idrop" ${ideaDropOpen?"open":""}><summary class="h2">${head}</summary>${grid(L)}</details>`
        :`<div class="igroup"><div class="h2">${head}</div>${grid(L)}</div>`}).join("")||none;
  // ---- wiring
  const clamp=()=>requestAnimationFrame(()=>box.querySelectorAll(".inotes").forEach(n=>{const m=n.nextElementSibling;
    if(m&&m.hidden&&n.clientHeight&&n.scrollHeight>n.clientHeight+8) m.hidden=false}));   // a hidden line is ~20px
  clamp();
  if($("#idrop")) $("#idrop").ontoggle=e=>{ideaDropOpen=e.target.open; clamp()};
  box.querySelectorAll(".imore").forEach(a=>a.onclick=e=>{e.preventDefault(); const n=a.previousElementSibling;
    a.textContent=n.classList.toggle("open")?"Show less":"Show more"});
  $("#itabs").querySelectorAll("[data-f]").forEach(a=>a.onclick=e=>{e.preventDefault(); S.ideaF=a.dataset.f;
    history.replaceState(null,"",a.getAttribute("href")); renderIdeas()});
  box.querySelectorAll("[data-row]").forEach(r=>{const tog=()=>{const id=+r.dataset.row;
      ideaOpen.has(id)?ideaOpen.delete(id):ideaOpen.add(id); renderIdeas()};
    r.onclick=e=>{if(!e.target.closest("select,button,a,input")) tog()};
    r.onkeydown=e=>{if((e.key==="Enter"||e.key===" ")&&e.target===r){e.preventDefault(); tog()}}});
  box.querySelectorAll("[data-st]").forEach(s=>s.onchange=()=>ideaPost({action:"update",id:+s.dataset.st,status:s.value}));
  box.querySelectorAll("[data-del]").forEach(b=>b.onclick=()=>{if(confirm("Delete idea #"+b.dataset.del+"?")) ideaPost({action:"delete",id:+b.dataset.del})});
  const editing=(id,on)=>{$("#iedit-"+id).style.display=on?"grid":"none"; $("#iview-"+id).style.display=on?"none":""};
  box.querySelectorAll("[data-edit]").forEach(b=>b.onclick=()=>{const id=b.dataset.edit; editing(id,$("#iedit-"+id).style.display==="none");
    $(`[data-et="${id}"]`).focus()});
  box.querySelectorAll("[data-ecancel]").forEach(b=>b.onclick=()=>{const id=b.dataset.ecancel, i=data.ideas.find(x=>x.id===+id);
    $(`[data-et="${id}"]`).value=i.title; $(`[data-er="${id}"]`).value=i.rule||""; $(`[data-en="${id}"]`).value=i.notes||""; editing(id,false)});
  box.querySelectorAll("[data-esave]").forEach(b=>b.onclick=()=>{const id=b.dataset.esave, t=$(`[data-et="${id}"]`).value.trim();
    if(!t){$(`[data-et="${id}"]`).focus(); return alert("The title can't be empty")}
    ideaPost({action:"update",id:+id,title:t,rule:$(`[data-er="${id}"]`).value,notes:$(`[data-en="${id}"]`).value})});
  box.querySelectorAll("[data-addref]").forEach(b=>b.onclick=()=>{const id=b.dataset.addref, u=$(`[data-ru="${id}"]`), url=u.value.trim();
    if(!/^https?:\/\/\S+$/.test(url)){u.focus();return alert("Paste a link that starts with http:// or https://")}
    ideaPost({action:"ref",id:+id,url,title:$(`[data-rt="${id}"]`).value})});
  box.querySelectorAll("[data-istart]").forEach(d=>{const id=+d.dataset.istart;
    d.ontoggle=()=>{if(d.open) $("#i"+id+"nvname").focus()};
    wireNewVideo("i"+id,id,()=>{d.open=false})});
  box.querySelectorAll("[data-unref]").forEach(b=>b.onclick=()=>ideaPost({action:"unref",id:+b.dataset.unref,url:b.dataset.url}));
  box.querySelectorAll("[data-goto]").forEach(a=>a.onclick=e=>{e.preventDefault(); const id="idea-"+a.dataset.goto;
    if(!document.getElementById(id)){S.ideaF=""; ideaQ=""; $("#iq").value=""; history.replaceState(null,"","#@ideas/all"); renderIdeas()}
    ideaShow(a.dataset.goto)});
}

export {ISTL, showIdeas};
