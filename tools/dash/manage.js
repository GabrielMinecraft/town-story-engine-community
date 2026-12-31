// Start, duplicate, rename and delete videos (#35; tools/video_admin.py), and the bin on the History page.
// Delete never deletes: it moves the folders to bounce/clips/.bin/, and only "Delete for good" there removes them.

import {$, esc, ic, gb} from "./core.js";
import {loadList} from "./list.js";

const H={"X-Dashboard":"1","Content-Type":"application/json"};
async function api(url,body){
  try{return await (await fetch(url,{method:"POST",headers:H,body:JSON.stringify(body||{})})).json()}catch(e){return {error:String(e)}}
}
const bad=t=>`<b style="color:var(--bad)">${esc(t)}</b>`;
// an idea's title as a video name, like video_admin.slug(): "I'm BOARD" -> im_board
const slug=t=>(t||"").toLowerCase().replace(/['’]/g,"").replace(/[^a-z0-9]+/g,"_").replace(/^_+|_+$/g,"").slice(0,40).replace(/_+$/,"");
const NAME_HELP="lowercase letters, digits, _ and -";

// ------------------------------------------------ New video: the Videos page (from scratch) and an idea's card
// p = a prefix for the ids (one form per idea card); idea = the idea's id, linked once the video is made
function newVideoHtml(p,idea,name){
  return `<div class="nvform" id="${p}nv">
    <label for="${p}nvname">Name <small>(the folder: ${NAME_HELP})</small></label>
    <div class="nvrow"><input id="${p}nvname" value="${esc(name||"")}" placeholder="lost_socks" maxlength="80" spellcheck="false"
      autocomplete="off" aria-describedby="${p}nvok"><small id="${p}nvok" role="status"></small></div>
    <label for="${p}nvscript">Script <small>(the narration; leave it empty and the assistant can write it)</small></label>
    <textarea id="${p}nvscript" rows="5" placeholder="In this town, ..."></textarea>
    <p class="note" style="margin:0">Runs <code>make_video.py new</code>: a folder in <code>bounce/clips/</code> with the script and a first
      plan (one beat per sentence) for the assistant to stage.${idea!=null?" The idea is marked <b>used</b> and linked to the new video.":""}</p>
    <span class="trow" style="margin:0"><button id="${p}nvgo">${ic("plus",14)} Start the video</button>
      <button class="ghost" id="${p}nvcancel">Cancel</button><span id="${p}nvmsg" role="status"></span></span></div>`;
}
function wireNewVideo(p,idea,onCancel){
  const nm=$("#"+p+"nvname"), ok=$("#"+p+"nvok"), go=$("#"+p+"nvgo"), msg=$("#"+p+"nvmsg");
  if(!nm) return;
  let tmr=0, seq=0;
  const check=async()=>{
    const n=nm.value.trim(), my=++seq; if(!n){ok.textContent=""; return}
    let r; try{r=await (await fetch("/api/newname?name="+encodeURIComponent(n))).json()}catch(e){return}
    if(my!==seq) return;
    ok.innerHTML=r.ok?`<span style="color:var(--ok)">${ic("check",12)} available</span>`:bad(r.error);
  };
  nm.oninput=()=>{clearTimeout(tmr); tmr=setTimeout(check,250)};
  nm.addEventListener("focus",()=>{if(nm.value&&!ok.textContent) check()},{once:true});   // not for every idea card drawn
  $("#"+p+"nvcancel").onclick=()=>onCancel&&onCancel();
  go.onclick=async()=>{
    const name=nm.value.trim(); if(!name){nm.focus(); return}
    go.disabled=true; msg.textContent="Starting...";
    const r=await api("/api/videos/new",{name,script:$("#"+p+"nvscript").value,idea});
    if(r.error){go.disabled=false; msg.innerHTML=bad(r.error); return}
    await loadList(); location.hash="#"+encodeURIComponent(r.name);
  };
}

// ------------------------------------------------ the video page: Duplicate, Rename, Delete (buttons in the crumbs row)
const manageButtons=()=>`<span class="vadm" role="group" aria-label="Manage this video">
  <button class="ghost sm" data-vadm="duplicate" title="Make a copy to work on (a v2)">${ic("copy",14)} Duplicate</button>
  <button class="ghost sm" data-vadm="rename" title="Change the video's name everywhere">${ic("pencil",14)} Rename</button>
  <button class="ghost sm" data-vadm="delete" title="Move this video to the bin">${ic("trash",14)} Delete</button></span>`;
function wireManage(v){
  const box=$("#vadmin"); if(!box) return;
  let open=null;
  document.querySelectorAll("[data-vadm]").forEach(b=>b.onclick=async()=>{
    const act=b.dataset.vadm;
    document.querySelectorAll("[data-vadm]").forEach(x=>x.setAttribute("aria-expanded",String(x===b&&open!==act)));
    if(open===act){open=null; box.hidden=true; box.innerHTML=""; return}
    open=act; box.hidden=false; box.innerHTML=`<p class="note">Looking at ${esc(v.name)}...</p>`;
    let I; try{I=await (await fetch("/api/videoadmin/"+encodeURIComponent(v.name))).json()}catch(e){box.innerHTML=bad(String(e)); return}
    if(open!==act) return;
    box.innerHTML=panel(act,v,I);
    wirePanel(act,v,I,()=>{open=null; box.hidden=true; box.innerHTML="";
      document.querySelectorAll("[data-vadm]").forEach(x=>x.setAttribute("aria-expanded","false"))});
    const f=box.querySelector("input,button:not(.ghost)"); if(f) f.focus();
  });
}
function contentsHtml(I){
  return `<ul class="vacont">${I.contents.map(c=>`<li><code>${esc(c.folder)}/</code>: ${c.files} file${c.files===1?"":"s"}, ${gb(c.bytes)}
    ${c.has.length?`<small>(${c.has.map(esc).join(", ")})</small>`:""}</li>`).join("")}</ul>`;
}
function panel(act,v,I){
  const links=I.links.length?I.links.map(esc).join(", "):"";
  const busy=I.busy?`<p class="note" style="color:var(--warn)">${ic("alert",13)} Not now: ${esc(I.busy)}.</p>`:"";
  const row=(id,val,btn,cls="")=>`<p class="vrow"><label for="${id}">New name</label> <input id="${id}" value="${esc(val)}" maxlength="80"
      spellcheck="false" autocomplete="off" style="width:16em"> <button id="vadgo" class="${cls}" ${I.busy&&act!=="duplicate"?"disabled":""}>${btn}</button>
      <button class="ghost" id="vadx">Cancel</button> <span id="vadmsg" role="status"></span></p>`;
  if(act==="duplicate") return `<h3 aria-level="2">${ic("copy",15)} Duplicate ${esc(v.name)}</h3>
    <p class="note">A new video with the script, the plan and staging (<code>plan.json</code>, <code>story.py</code>, the sound plans)
      and the pre-production docs${I.links.some(l=>l.startsWith("scripts/"))?", and a copy of the planning doc":""}.
      No voice, pictures, renders or notes: it starts again from the voice. The original isn't changed.</p>
    ${row("vadname",I.suggest||v.name+"_v2",`${ic("copy",14)} Duplicate`)}`;
  if(act==="rename") return `<h3 aria-level="2">${ic("pencil",15)} Rename ${esc(v.name)}</h3>
    <p class="note">Changes the folder name${I.contents.length>1?"s":""} and every file that names it${links?`: ${links}`:""}.
      All together: if a folder can't move (a file in it is open), nothing changes.
      ${I.uploaded?" <b>It's already uploaded:</b> this changes the name here, not the video online.":""}</p>${busy}
    ${row("vadname",v.name,`${ic("pencil",14)} Rename`)}`;
  return `<h3 aria-level="2">${ic("trash",15)} Delete ${esc(v.name)}</h3>
    <p class="note">Moves it to the bin, where it stays until you empty the bin (History page); you can restore it from there. In it:</p>
    ${contentsHtml(I)}
    ${I.uploaded?`<p class="note"><b>It's uploaded.</b> The video online isn't touched.</p>`:""}
    ${links?`<p class="note">These keep its name, so a restore puts everything back: ${links}.</p>`:""}${busy}
    <p class="vrow"><button id="vadgo" class="bad" ${I.busy?"disabled":""}>${ic("trash",14)} Move to the bin</button>
      <button class="ghost" id="vadx">Cancel</button> <span id="vadmsg" role="status"></span></p>`;
}
function wirePanel(act,v,I,close){
  const go=$("#vadgo"), msg=$("#vadmsg"), nm=$("#vadname");
  $("#vadx").onclick=close;
  if(nm){nm.select(); nm.onkeydown=e=>{if(e.key==="Enter") go.click(); if(e.key==="Escape") close()}}
  go.onclick=async()=>{
    const to=nm?nm.value.trim():"";
    if(nm&&(!to||to===v.name)){nm.focus(); msg.innerHTML=bad(to?"That's its name now.":"Type a name."); return}
    go.disabled=true; msg.textContent=act==="delete"?"Moving...":act==="rename"?"Renaming...":"Copying...";
    const r=await api("/api/videoadmin/"+encodeURIComponent(v.name),{action:act,to});
    if(r.error){go.disabled=false; msg.innerHTML=bad(r.error); return}
    await loadList();
    location.hash=act==="delete"?"#@history":"#"+encodeURIComponent(r.name);
  };
}

// ------------------------------------------------ History: the bin
async function binHtml(){
  let items; try{items=(await (await fetch("/api/bin")).json()).items}catch(e){return ""}
  if(!items.length) return "";
  const tot=items.reduce((a,x)=>a+x.bytes,0);
  return `<section class="hbin" id="hbin"><div class="sh"><h3 aria-level="2">${ic("trash",16)} The bin <span class="n">${items.length}</span></h3><span class="grow"></span>
      <button class="sm bad" id="binempty">Empty the bin (${gb(tot)})</button></div>
    <p class="note">Deleted videos, in <code>bounce/clips/.bin/</code>. <b>Restore</b> puts one back as it was; emptying the bin deletes them for good.</p>
    <div class="mdt"><table class="hist"><thead><tr><th>video</th><th>deleted</th><th>size</th><th>it had</th><th><span class="vh">actions</span></th></tr></thead><tbody>
    ${items.map(x=>`<tr><td><b>${esc(x.name)}</b></td><td class="nw">${esc(x.deleted)}</td><td class="nw">${gb(x.bytes)}</td>
      <td><small>${x.has.map(esc).join(", ")}</small></td>
      <td class="nw"><button class="sm ghost" data-restore="${esc(x.id)}" ${x.taken?`disabled title="There's a video called ${esc(x.name)} again: rename that one first"`:""}>Restore</button>
        <button class="sm ghost" data-forgood="${esc(x.id)}" data-n="${esc(x.name)}" data-gb="${gb(x.bytes)}">Delete for good</button></td></tr>`).join("")}
    </tbody></table></div><div id="binmsg" class="note" role="status"></div></section>`;
}
function wireBin(reload){
  const msg=$("#binmsg"); if(!msg) return;
  const run=async(body,b)=>{b.disabled=true; const r=await api("/api/bin",body);
    if(r.error||(r.failed&&r.failed.length)){b.disabled=false; msg.innerHTML=bad(r.error||"Couldn't delete: "+r.failed.join("; ")); return}
    await loadList(); reload(body.action==="restore"?r.name:null)};
  document.querySelectorAll("[data-restore]").forEach(b=>b.onclick=()=>run({action:"restore",id:b.dataset.restore},b));
  document.querySelectorAll("[data-forgood]").forEach(b=>b.onclick=()=>{
    if(confirm(`Delete "${b.dataset.n}" for good (${b.dataset.gb})?\n\nIts folders are deleted. This can't be undone.`)) run({action:"empty",id:b.dataset.forgood},b)});
  $("#binempty").onclick=()=>{const n=document.querySelectorAll("[data-forgood]").length;
    if(confirm(`Delete the ${n} video${n===1?"":"s"} in the bin for good?\n\n`+[...document.querySelectorAll("[data-forgood]")].map(b=>"  "+b.dataset.n+"  ("+b.dataset.gb+")").join("\n")
      +"\n\nThis can't be undone.")) run({action:"empty"},$("#binempty"))};
}

export {slug, newVideoHtml, wireNewVideo, manageButtons, wireManage, binHtml, wireBin};
