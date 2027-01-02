// The Notes page: my-notes/staging-issues.md, what-works.md, roadmap.md.

import {S, $, esc, store, ic, md, setNav, smooth} from "./core.js";
import {renderList} from "./list.js";

// ------------------------------------------------ notes: my-notes/staging-issues.md, what-works.md, roadmap.md
// /api/notes returns the three files; search runs here, entry by entry (a bullet with its wrapped lines, or a
// paragraph), under the heading it sits in. POST /api/notes/trap appends a new bullet to a staging-issues section.
let notesData=null, noteF="traps", noteQ="", trapForm=false, noteEdit=false, drafts={};   // noteEdit: the file open in a text box
const vlink=h=>h.replace(/\[([A-Za-z0-9_\-]+(?:, *[A-Za-z0-9_\-]+)*)\]/g,(m,list)=>{     // [video_a, video_b] -> links
  const names=list.split(/, */), known=n=>S.VIDS.some(v=>v.name===n);
  return names.some(known)?names.map(n=>known(n)?`<a class="vtag" href="#${n}">${n}</a>`:n).join(" "):m})
  .replace(/^(\d{4}-\d\d-\d\d: )([A-Za-z0-9_\-]+)(?=[: ])/,(m,d,n)=>S.VIDS.some(v=>v.name===n)?`${d}<a class="vtag" href="#${n}">${n}</a>`:m);  // what-works.md
function noteEntries(text){                           // [{head, text}]: headings, bullets (+ wrapped lines), paragraphs
  const out=[]; let cur=null;
  for(const l of text.split("\n")){
    if(/^#{1,4}\s/.test(l)){out.push(cur={head:true,text:l}); cur=null; continue}
    if(!l.trim()){cur=null; continue}
    if(/^\s*[-*]\s+/.test(l)||!cur||cur.head) out.push(cur={head:false,text:l}); else cur.text+="\n"+l;
  }
  return out;
}
function markHits(root,q){                            // wrap every match of q in <mark>, text nodes only
  const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT), nodes=[]; let n;
  while((n=w.nextNode())) if(n.nodeValue.toLowerCase().includes(q)) nodes.push(n);
  for(const t of nodes){const f=document.createDocumentFragment(), s=t.nodeValue, lo=s.toLowerCase(); let i=0, j;
    while((j=lo.indexOf(q,i))>=0){f.append(s.slice(i,j)); const m=document.createElement("mark"); m.textContent=s.slice(j,j+q.length); f.append(m); i=j+q.length}
    f.append(s.slice(i)); t.replaceWith(f)}
}
function renderNotes(){
  const box=$("#nbody"); if(!box) return;
  const q=noteQ.trim().toLowerCase();
  if(!q){
    const F=notesData.files.find(f=>f.key===noteF)||notesData.files[0];
    if(noteEdit) return editNote(box,F);
    box.innerHTML=`<p class="nfile"><code>${esc(F.file)}</code> <button class="sm ghost" id="nedit">${ic("pencil",12)} Edit</button></p>
      ${F.sections.length>2?`<div class="ntoc">${F.sections.map((s,k)=>`<a href="javascript:void 0" data-sec="${k}">${esc(s)}</a>`).join("")}</div>`:""}
      <div class="md">${F.text.trim()?md(F.text,vlink,2):`<p class="note">This file is empty.</p>`}</div>`;
    const h2=[...box.querySelectorAll(".md h4")];       // "## x" renders as h4
    box.querySelectorAll(".ntoc a").forEach(a=>a.onclick=()=>{const h=h2[+a.dataset.sec]; if(h) h.scrollIntoView({behavior:smooth()})});
    $("#nedit").onclick=()=>{noteEdit=true; renderNotes()};
    return;
  }
  let total=0;
  box.innerHTML=notesData.files.map(F=>{
    let head=null, used=null; const keep=[];
    for(const e of noteEntries(F.text)){
      if(e.head){head=e; continue}
      if(!e.text.toLowerCase().includes(q)) continue;
      if(head&&used!==head){keep.push(head.text); used=head}
      keep.push(e.text); total++;
    }
    const n=keep.filter(t=>!/^#/.test(t)).length;
    return n?`<section class="nsec"><h3 aria-level="2" class="wic"><span class="sic">${ic("doc",16)}</span>${esc(F.title)} <span class="note">${n} match${n>1?"es":""}</span></h3>
      <div class="md">${md(keep.join("\n\n"),vlink)}</div></section>`:"";
  }).join("")||`<p class="note">Nothing in the notes matches &ldquo;${esc(noteQ.trim())}&rdquo;.</p>`;
  markHits(box,q);
}
// Edit a whole notes file as text (POST /api/notes/save). The server keeps a copy of the old file in
// my-notes/.backups (the last 5 of each) and refuses if the file changed after this page loaded it.
function editNote(box,F){
  box.innerHTML=`<p class="nfile"><code>${esc(F.file)}</code> <span class="note">editing: Markdown, as the file is</span></p>
    <textarea id="ntext" class="ntext" spellcheck="true" aria-label="${esc(F.title)}">${esc(drafts[F.key]??F.text)}</textarea>
    <div class="trow"><button id="nsave">Save</button><button id="nback" class="ghost">Cancel</button>
      <span class="note">A copy of the old file is kept in <code>my-notes/.backups/</code> (the last 5).</span> <span id="nemsg" class="note" role="status"></span></div>`;
  const t=$("#ntext"); t.focus();
  t.oninput=()=>{drafts[F.key]=t.value};             // kept while you search or switch tabs; Edit brings it back
  $("#nback").onclick=()=>{if(t.value!==F.text&&!confirm("Throw away your edits?")) return; delete drafts[F.key]; noteEdit=false; renderNotes()};
  $("#nsave").onclick=async()=>{
    const b=$("#nsave"); b.disabled=true;
    let r; try{r=await (await fetch("/api/notes/save",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},
      body:JSON.stringify({key:F.key,text:t.value,mtime:F.mtime})})).json()}catch(e){r={error:"the dashboard server didn't answer"}}
    if(r.error){b.disabled=false; $("#nemsg").innerHTML=`<b style="color:var(--bad)">Not saved: ${esc(r.error)}</b>`; return}
    delete drafts[F.key]; noteEdit=false; showNotes(F.key,r)};
}
async function showNotes(f,data){
  S.current=null; setNav("notes"); renderList(false);
  if(f&&f!==noteF) noteEdit=false;
  if(f) noteF=f;
  data=notesData=data||await (await fetch("/api/notes")).json();
  if(!location.hash.startsWith("#@notes")) return;
  const T=data.files.find(x=>x.key==="traps"), cnt=F=>(F.text.match(/^\s*[-*]\s+/gm)||[]).length;
  $("#main").innerHTML=`<div class="page"><div class="phead"><div><h1>Notes</h1>
      <p class="sub">What staging taught us, what worked on the channel, and what's next. Skim the traps before you stage a new video.</p></div>
      <div class="grow"></div><div class="pacts"><button id="nnew">${ic("plus",15)} New trap</button></div></div>
    <section id="nform" class="iform" ${trapForm?"":"hidden"}><h3 aria-level="2" class="wic"><span class="sic">${ic("alert",16)}</span>New staging trap</h3><div class="idea-form">
      <select id="nsec">${T.sections.map(s=>`<option ${s===store.get("trapSection")?"selected":""}>${esc(s)}</option>`).join("")}</select>
      <input id="nlead" placeholder="What went wrong, in one line, e.g. Signs facing the sun wash out">
      <textarea id="ndet" rows="3" placeholder="Why, and what to do instead (optional)"></textarea>
      <input id="nvid" list="nvids" style="grid-column:1/-1" placeholder="The video it came from, e.g. video_a (more than one: video_a, video_b)" spellcheck="false">
      <datalist id="nvids">${S.VIDS.map(v=>`<option value="${esc(v.name)}">`).join("")}</datalist>
      <p class="note" style="margin:0;grid-column:1/-1">Added to the end of the section in <code>${esc(T.file)}</code>. Same problem again? Edit the old entry in the file instead.</p>
      <span class="trow" style="margin:0"><button id="nadd">Add trap</button><button id="ncancel" class="ghost">Cancel</button> <span id="nmsg" class="note" role="status"></span></span></div></section>
    <div class="tbar"><div class="seg">${data.files.map(F=>`<a href="#@notes/${F.key}" class="${F.key===noteF&&!noteQ.trim()?"on":""}">${esc(F.title)} <span class="n">${cnt(F)}</span></a>`).join("")}</div>
      <span class="grow"></span>
      <div class="isearch">${ic("search",15)}<input type="search" id="nq" placeholder="Search all notes" value="${esc(noteQ)}" spellcheck="false"></div></div>
    <div id="nbody"></div></div>`;
  renderNotes();
  $("#main").querySelectorAll(".tbar .seg a").forEach(a=>a.onclick=()=>{noteQ=""});   // a tab ends the search
  $("#nq").oninput=e=>{noteQ=e.target.value; renderNotes();
    $("#main").querySelectorAll(".tbar .seg a").forEach(a=>a.classList.toggle("on",!noteQ.trim()&&a.getAttribute("href")==="#@notes/"+noteF))};
  $("#nnew").onclick=()=>{trapForm=true; $("#nform").hidden=false; $("#nlead").focus()};
  $("#ncancel").onclick=()=>{trapForm=false; $("#nform").hidden=true};
  $("#nadd").onclick=async()=>{
    const b=$("#nadd"); b.disabled=true;
    const body={section:$("#nsec").value, lead:$("#nlead").value, detail:$("#ndet").value, videos:$("#nvid").value};
    let r; try{r=await (await fetch("/api/notes/trap",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)})).json()}
    catch(e){r={error:"the dashboard server didn't answer"}}
    if(r.error){$("#nmsg").innerHTML=`<b style="color:var(--bad)">Not added: ${esc(r.error)}</b>`; b.disabled=false; return}
    store.set("trapSection",body.section); trapForm=false; noteQ=""; noteF="traps";
    await showNotes(undefined,r);
    let el=[...$("#nbody").querySelectorAll(".md h4")].find(x=>x.textContent===body.section), ul=null;
    while(el&&(el=el.nextElementSibling)&&el.tagName!=="H4") if(el.tagName==="UL") ul=el;   // the section's last list
    const li=ul&&ul.lastElementChild;
    if(li){li.scrollIntoView({block:"center"}); li.style.outline="2px solid var(--accent)"; li.style.borderRadius="4px"; setTimeout(()=>li.style.outline="",2500)}
  };
}

export {showNotes};
