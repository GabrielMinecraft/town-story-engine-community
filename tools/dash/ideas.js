// The Ideas page: the ideas backlog (tools/ideas.py, my-notes/ideas.json).

import {S, $, esc, store, ic, setNav, labOn, labBadge} from "./core.js";
import {loadList} from "./list.js";
import {flash} from "./video.js";
import {slug} from "./manage.js";
import {dialog} from "./dialog.js";
import {openLb} from "./lightbox.js";

// ------------------------------------------------ ideas
// "All" groups them by status (up next first; dropped folded away); a status chip shows just that one.
// List view (the default): one compact row per idea, a click opens its full card under the row. Cards: the old grid.
let ideaQ="", ideaForm=false, ideaDropOpen=false, ideaData=null, pitchForm=false, pitchN=3;
let ideaView=store.get("ideaView")||"list", ideaSort=store.get("ideaSort")||"new", ideaCF=store.get("ideaCF")||"";
const ideaOpen=new Set(), cardOpen=new Set();
// the pitch card (#42; tools/ideas.py card()): a complete card sorts by its total, a partly scored one after them
const cscore=i=>{const c=i.card||{}; return c.complete?c.version*(c.max+1)+c.total:c.answered?-1:-2};
const ISORT={new:["Newest",(a,b)=>b.id-a.id],old:["Oldest",(a,b)=>a.id-b.id],
  az:["Title A-Z",(a,b)=>a.title.localeCompare(b.title,undefined,{sensitivity:"base"})],
  rep:["Repeats first",(a,b)=>(b.similar||[]).length-(a.similar||[]).length||b.id-a.id],
  score:["Score by rubric",(a,b)=>cscore(b)-cscore(a)||b.id-a.id],
  date:["Soonest date",(a,b)=>dkey(a)-dkey(b)||b.id-a.id]};
const live_=i=>i.status!=="used"&&i.status!=="dropped";
// the row's calendar tag, and the card's line: red-ish once it's due (start it now), faded once a one-off date is gone
function dateTag(i){
  const w=i.when; if(!w) return "";
  const due=w.state==="due"&&live_(i);
  return `<span class="idue w-${live_(i)?w.state:"done"}" title="Saved for ${esc(w.label)}: ${esc(w.text)}${due?". Start it now":""}">${ic("cal",12)} ${esc(w.label)}</span>`;
}
function dateLine(i){
  const w=i.when; if(!w) return "";
  const due=w.state==="due"&&live_(i);
  return `<p class="ifor w-${live_(i)?w.state:"done"}">${ic("cal",13)}<span>Saved for <b>${esc(w.label)}</b>, ${esc(w.text)}${due?`: <b>start it now</b> (it takes about ${Math.round(w.lead/7)} weeks to make)`:w.state==="past"?": gone by":""}</span></p>`;
}
const forInput=(attr,i)=>`<div class="ipf iforin"><label><span>Saved for a date <small>(a season comes round every year)</small></span><input ${attr} list="iseasons" value="${esc(i.for||"")}" placeholder="thanksgiving, christmas 2027 or 2027-11-25" maxlength="40"></label></div>`;
const ICF={"":["Every idea",()=>true],none:["Not scored yet",i=>!(i.card||{}).answered],
  failed:["Failed a gate",i=>((i.card||{}).failed||[]).length>0],guess:["Guesses to check",i=>(i.card||{}).guess],
  open:["Gates to check",i=>((i.card||{}).open||[]).length>0],dated:["Saved for a date",i=>!!i.when],
  links:["Links to check",i=>(i.suggest||[]).length>0||(i.linked||[]).some(d=>d.by==="agent")]};
// saved for a date (#80; ideas.when()): the days to its next date, gone-by and undated ones last
// Labs (#107): with Sparks and links off, the "Links to check" filter isn't offered (a saved pick waits for it)
const curCF=()=>ideaCF==="links"&&!labOn("sparks")?"":ideaCF;
const dkey=i=>i.when&&i.when.state!=="past"?i.when.days:1e6;
// the pitch lines (#42; ideas.PITCH_FIELDS): first sentence, first frame, personal stakes early, why it could work
function pitchLines(i){
  const L=(ideaData.fields||[]).filter(f=>i[f.key]);
  return L.length?`<dl class="ipitch">${L.map(f=>`<dt>${esc(f.label)}</dt><dd>${esc(i[f.key])}</dd>`).join("")}</dl>`:"";
}
const pitchInputs=(id,i)=>`<div class="ipf">${(ideaData&&ideaData.fields||[]).map(f=>`<label><span>${esc(f.label)}</span><input data-pf="${id}:${f.key}" value="${esc(i[f.key]||"")}" placeholder="${esc(f.hint)}" maxlength="400"></label>`).join("")}</div>`;
const pitchValues=id=>Object.fromEntries((ideaData.fields||[]).map(f=>[f.key,($(`[data-pf="${id}:${f.key}"]`)||{}).value||""]));
// the score badge on a row: total/8 once all four are answered (a dashed ring while any of it is a guess)
function cardBadge(i){
  const c=i.card; if(!c) return "";
  if(c.failed.length&&i.status!=="used"&&i.status!=="dropped") return `<span class="pbadge bad" title="Fails a gate: ${esc(c.failed.join(", "))}. Fix it or drop it">${ic("x",11)} gate</span>`;
  if(!c.answered) return "";
  const col=c.complete?"rated":"part"; // no pass threshold until the channel can calibrate the card
  return `<span class="pbadge ${col}${c.guess?" guess":""}" title="Pitch card v${c.version}: ${c.complete?c.total+" of "+c.max:c.answered+" of 4 questions answered"}${c.guess?" (the assistant's guess: check it)":""}">${c.complete?c.total:c.total+"+"}<small>/${c.max} · v${c.version}</small></span>`;
}
const GMARK={pass:["check","ok","Passes"],fail:["x","bad","Fails"],check:["alert","dim","Not checked yet"]};
function pitchCard(i){
  const D=ideaData.card, c=i.card; if(!D||!c) return "";
  const questions=D.rubrics[c.version];
  const who=by=>by==="agent"?`<span class="pguess">guess</span>`:by==="auto"?`<span class="pauto">worked out</span>`:"";
  const head=c.failed.length?`<span class="pbadge bad">fails a gate</span>`:c.complete?`<b>${c.total}</b><small>/${c.max}</small>`
    :`<span class="pdim">${c.answered} of ${questions.length} answered</span>`;
  return `<details class="pcard" data-pcard="${i.id}" ${cardOpen.has(i.id)?"open":""}><summary>${ic("check",13)} Pitch card v${c.version} ${head}${c.guess?` <span class="pguess">has guesses</span>`:""}</summary>
    <p class="note">${c.version===1?"Legacy card (v1): earlier answers keep their original questions.":"Story pitch card (v2): clarity, curiosity, personal stakes and potential payoff."} Two gates first (a failed one means fix it or drop it), then four questions, 0/1/2 each. There is no numeric pass threshold yet.
      A <span class="pguess">guess</span> is the assistant's; your answer always wins.</p>
    <div class="pgates">${D.gates.map(g=>{const x=c.gates[g.key], m=GMARK[x.v];
      return `<div class="pgate ${m[1]}"><span class="pgi" title="${m[2]}">${ic(m[0],13)}</span>
        <span class="sqq">${esc(g.q)}${x.why||x.by!=="user"?`<small>${esc(x.why||"")} ${x.by==="auto"&&g.how!=="auto"?"":who(x.by)}</small>`:""}</span>
        <span class="sb">${["pass","fail"].map(v=>`<button class="sm ${x.v===v&&x.by!=="auto"?"on "+(v==="pass"?"s2":"s0")+(x.by==="agent"?" guess":""):"ghost"}" data-pg="${i.id}" data-gate="${g.key}" data-gv="${v}">${v==="pass"?"Passes":"Fails"}</button>`).join("")}
          ${x.by!=="auto"&&g.how==="auto"?`<button class="sm ghost" data-pg="${i.id}" data-gate="${g.key}" data-gv="" title="Back to the worked-out answer">Reset</button>`:""}</span></div>`}).join("")}
      <div class="pgate pneeds"><span class="pgi" title="What the engine would need built: information, never a gate">${ic("plus",13)}</span>
        <span class="sqq">To build <small>information only: building never fails an idea ${c.needs?who(c.needs.by):""}</small></span>
        <span class="pnrow"><input data-pn="${i.id}" value="${esc(c.needs?c.needs.v:"")}" placeholder="${c.needs&&!c.needs.v?"nothing to build":"e.g. a dragon, its nest (empty = nothing)"}">
          <button class="sm ghost" data-pns="${i.id}">Save</button></span></div></div>
    <div class="sc">${questions.map(q=>{const x=c.score[q.n];
      return `<div class="sq"><span class="sn">${q.n}</span><span class="sqq">${esc(q.q)}${x&&(x.note||x.by==="agent")?`<small>${esc(x.note||"")} ${who(x.by)}</small>`:""}</span>
        <span class="sb">${q.opts.map((o,k)=>`<button class="sm ${x&&x.v===k?"on s"+k+(x.by==="agent"?" guess":""):"ghost"}" data-pq="${i.id}" data-q="${q.n}" data-qv="${k}" title="${k}: ${esc(o)}">${k} &middot; ${esc(o)}</button>`).join("")}</span></div>`}).join("")}</div>
    ${c.guess?`<span class="trow"><button class="sm" data-pconfirm="${i.id}">${ic("check",13)} The guesses are right</button><span class="note" style="margin:0">or click the answer you'd give instead</span></span>`:""}
  </details>`;
}
// ---- the first-frame still (#42; tools/idea_stills.py): a rough picture of 0 s, drawn from the one-beat plan the
// assistant writes (my-notes/idea_stills/<id>.plan.json). i.pic = {state, url, missing, error}.
function stillFig(i){
  const p=i.pic||{state:"none"}, live=live_(i), redo=live&&p.state!=="none"&&p.state!=="bad"&&p.state!=="missing";
  const btn=redo?`<button class="sm ghost" data-still="${i.id}" title="Draw this idea's first frame again (preview quality)">${ic("redo",12)} ${p.state==="ready"||p.state==="stale"?"Draw again":"Draw it"}</button>`:"";
  if(p.url&&p.state!=="missing") return `<figure class="istill"><a href="${esc(p.url)}" target="_blank" rel="noopener" title="Open full size"><img src="${esc(p.url)}" alt="First frame of ${esc(i.title)}" loading="lazy"></a>
    <figcaption>${p.state==="stale"?`<span class="pguess">out of date</span> `:""}0 s ${btn}</figcaption></figure>`;
  const what=p.state==="missing"?`<b>No still yet:</b> it needs ${esc(p.missing.join(", "))} built first`
    :p.state==="bad"?`<b>The still's plan is broken:</b> ${esc(p.error)}`
    :p.state==="plan"?"Staged, not drawn yet":"No still yet: the assistant stages one when it pitches";
  return `<figure class="istill none ${p.state}"><div class="iph">${ic("image",22)}<span>${what}</span></div><figcaption>${btn}</figcaption></figure>`;
}
let stillTimer=0;
async function stillPost(url,body){
  try{return await (await fetch(url,{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body||{})})).json()}
  catch(e){return {error:String(e)}}
}
// the stills job box (like a render's progress box): what it's drawing, the last log lines, Stop
function renderStills(s){
  const box=$("#istills"); if(!box) return;
  const j=s&&s.job, n=s?s.todo:0;
  clearTimeout(stillTimer);
  if(j&&j.running){
    const m=[...(j.log||"").matchAll(/\[(\d+)\/(\d+)\]/g)].pop();
    box.innerHTML=`<div class="prog"><b>${esc(j.label)}</b> (preview quality, started ${j.seconds} s ago)${m?` &middot; ${m[1]} of ${m[2]}`:""}
      <button class="sm ghost" id="istop" style="margin-left:8px">Stop</button>
      <details open><summary>what it's doing (last lines)</summary><pre>${esc(j.log)}</pre></details></div>`;
    $("#istop").onclick=async()=>renderStills(await stillPost("/api/ideas/stills-stop"));
    stillTimer=setTimeout(pollStills,1500);
    box.dataset.ran="1";
    return;
  }
  const done=j&&box.dataset.ran==="1";
  if(done){box.dataset.ran=""; showIdeas()}                  // the new pictures and states
  box.innerHTML=(j&&!j.running&&(j.stopped||j.rc)&&store.get("istill:"+j.seconds+j.label)!=="1"
      ?`<div class="prog stalled"><b>${esc(j.label)} ${j.stopped?"stopped":"had a problem"}.</b> ${j.stopped?"The stills drawn so far are kept.":""}
        <button class="sm ghost" id="iok" style="margin-left:8px">OK</button><details><summary>last lines</summary><pre>${esc(j.log)}</pre></details></div>`:"")
    +(n?`<div class="preq">${ic("image",15)}<span><b>${n} idea${n===1?" is":"s are"} staged but not drawn yet.</b>
        <small>A rough first frame each, at preview quality (a few seconds each).</small></span>
        <button class="sm" id="idraw">${ic("image",13)} Draw the stills</button></div>`:"");
  const ok=$("#iok"); if(ok) ok.onclick=()=>{store.set("istill:"+j.seconds+j.label,"1"); renderStills(s)};
  const go=$("#idraw"); if(go) go.onclick=async()=>{go.disabled=true; const r=await stillPost("/api/ideas/stills",{});
    if(r.error) alert(r.error); renderStills(r)};
}
async function pollStills(){
  if(!location.hash.startsWith("#@ideas")) return;
  let s; try{s=await (await fetch("/api/ideas/stills")).json()}catch(e){return}
  renderStills(s);
}
// ---- Make this (#42): the video from the idea (video_admin.make_from_idea), asked first, never over a video
function makeHtml(i){
  const p=i.pic||{}, staged=p.state&&p.state!=="none"&&p.state!=="bad";
  return `<details class="istart" data-make="${i.id}"><summary>${ic("film",13)} Make this</summary><div class="nvform">
    <label for="mk${i.id}">Name <small>(the folder: lowercase letters, digits, _ and -)</small></label>
    <div class="nvrow"><input id="mk${i.id}" value="${esc(slug(i.title))}" maxlength="80" spellcheck="false" autocomplete="off"><small id="mk${i.id}ok" role="status"></small></div>
    <p class="note" style="margin:0">Starts the video in <code>bounce/clips/</code> with ${i.first?"the first sentence above":i.rule?"the rule":"an empty script"} as its script${staged?", and its first beat staged like the still":""},
      marks this idea <b>used</b> and opens the video's page. An existing video is never overwritten.</p>
    <span class="trow" style="margin:0"><button data-mkgo="${i.id}">${ic("check",14)} Yes, make it</button>
      <button class="ghost" data-mkno="${i.id}">Cancel</button><span id="mk${i.id}msg" role="status"></span></span></div></details>`;
}
function wireMake(box){
  box.querySelectorAll("[data-make]").forEach(d=>{const id=+d.dataset.make, nm=$("#mk"+id), ok=$("#mk"+id+"ok"), msg=$("#mk"+id+"msg");
    let tmr=0;
    const check=async()=>{const n=nm.value.trim(); if(!n){ok.textContent=""; return}
      let r; try{r=await (await fetch("/api/newname?name="+encodeURIComponent(n))).json()}catch(e){return}
      ok.innerHTML=r.ok?`<span style="color:var(--ok)">${ic("check",12)} available</span>`:`<b style="color:var(--bad)">${esc(r.error)}</b>`};
    d.ontoggle=()=>{if(d.open){nm.focus(); check()}};
    nm.oninput=()=>{clearTimeout(tmr); tmr=setTimeout(check,250)};
    d.querySelector("[data-mkno]").onclick=()=>{d.open=false};
    d.querySelector("[data-mkgo]").onclick=async e=>{const b=e.currentTarget, name=nm.value.trim(); if(!name) return nm.focus();
      b.disabled=true; msg.textContent="Starting...";
      const r=await stillPost("/api/ideas/make",{id,name});
      if(r.error){b.disabled=false; msg.innerHTML=`<b style="color:var(--bad)">${esc(r.error)}</b>`; return}
      await loadList(); location.hash="#"+encodeURIComponent(r.name)}});
}
// ---- new pitches (#42): the ideas of a request that came in (done, not "Got it" yet, or still arriving) stand out,
// and the page jumps to them once per request
function freshIds(){
  return new Set((ideaData.requests||[]).flatMap(r=>(r.made||[]).map(m=>m.id)));
}
const IST=["next","maybe","new","used","dropped"], ISTL={next:"Up next",maybe:"Maybe",new:"New",used:"Used",dropped:"Dropped"};
async function ideaPost(body,full){
  const r=await fetch("/api/ideas",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)});
  if(!r.ok) return alert("Could not save: "+await r.text());
  ideaData=await r.json(); if(full) showIdeas(ideaData); else {renderIdeas(); renderRequests(); renderSparks()}
}
// ---- Sparks (#102 step 1; ideas.add_spark, my-notes/sparks.json): a quick box for half-thoughts, one line each.
// A spark grows into an idea (the New idea form, filled in), is linked to ideas, seeds a pitch request, or is dropped.
let ideaGrow=null, pitchSpark=null, sparkDoneOpen=false;
// the order (#102): newest or oldest first, remembered; the pinned open ones stay on top either way
let sparkSort=store.get("sparkSort")==="old"?"old":"new";
const sparkOrder=(a,b)=>sparkSort==="old"?a.id-b.id:b.id-a.id;
// keep the user's place after a click (#102): the browser's own focus() scroll centres a control that's out of view,
// in the list's box and on the page, which hid the top of the list or the section. So focus without it, then scroll
// the least that shows it, or its whole row (nothing when it's already in view)
const sparkFocus=el=>{if(!el) return; el.focus({preventScroll:true}); (el.closest("li.spk")||el).scrollIntoView({block:"nearest",inline:"nearest"})};
// scroll only the list's own box to show a row (the page stays where it is)
function showInList(li){
  const l=li&&li.closest(".isplist"); if(!l) return;
  const r=li.getBoundingClientRect(), b=l.getBoundingClientRect();
  if(r.top<b.top) l.scrollTop-=b.top-r.top; else if(r.bottom>b.bottom) l.scrollTop+=Math.min(r.bottom-b.bottom,r.top-b.top);
}
async function sparkPost(body){
  const msg=$("#ispmsg");
  let r; try{r=await fetch("/api/ideas",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)})}
  catch(e){msg.textContent="Could not save: "+e; return false}
  if(!r.ok){msg.textContent=await r.text(); return false}
  ideaData=await r.json(); renderSparks(); renderIdeas(); return true;
}
// "are you sure?" (#102: Merge, removing a picture, Delete for good): a small dialog (tools/dash/dialog.js: focus in, Tab kept inside, Esc or Cancel
// closes it and focus goes back), made the first time. Resolves true for Yes, false for anything else.
let askD=null, askDone=null;
function askSure(title,html,yes){
  let el=$("#spask");
  if(!el||!askD){
    document.body.insertAdjacentHTML("beforeend",`<div id="spask"><div><h3 id="spaskh"></h3><p id="spaskp"></p>
      <p class="trow" style="margin:14px 0 0"><button id="spaskyes"></button><button class="ghost" id="spaskno">Cancel</button></p></div></div>`);
    el=$("#spask");
    askD=dialog(el,{box:el.firstElementChild,labelledby:"spaskh",focus:"#spaskno",
      onClose:()=>{const f=askDone; askDone=null; if(f) f(false)}});
    el.onclick=e=>{if(e.target===el) askD.close()};
    $("#spaskno").onclick=()=>askD.close();
    $("#spaskyes").onclick=()=>{const f=askDone; askDone=null; askD.close(); if(f) f(true)};
  }
  $("#spaskh").textContent=title; $("#spaskp").innerHTML=html; $("#spaskyes").textContent=yes;
  return new Promise(res=>{askDone=res; askD.open()});
}
function gotoIdea(id){
  if(!document.getElementById("idea-"+id)){S.ideaF=""; ideaQ=""; $("#iq").value=""; history.replaceState(null,"","#@ideas/all"); renderIdeas()}
  ideaShow(id);
}
// the section folds (#102): its heading is a button (aria-expanded) that opens and shuts it, remembered; folded, it
// says how many sparks are open
let sparkFold=store.get("sparksFold")==="1";
const openSparks=data=>(data.sparks||[]).filter(s=>s.state==="open").length;
const foldCount=n=>`${n} open spark${n===1?"":"s"}`;
const sparksHtml=data=>`<section id="isparks" class="isparks${sparkFold?" folded":""}" aria-labelledby="isph">
    <div class="isphead"><h3 aria-level="2" id="isph" class="wic"><button type="button" id="ispfold" class="ispfold" aria-expanded="${!sparkFold}" aria-controls="ispbody" title="${sparkFold?"Open":"Fold away"} the sparks"><span class="chev">${ic("chevr",14)}</span><span class="sic">${ic("star",15)}</span><span>Sparks ${labBadge("sparks")} <small>half-thoughts, not ideas yet</small></span>
      <span class="ispn" id="ispn" ${sparkFold?"":"hidden"}>${foldCount(openSparks(data))}</span></button></h3>
      <select id="ispsort" ${sparkFold?"hidden":""} class="isort" aria-label="Order of the sparks" title="Order of the sparks (pinned ones stay on top)">${[["new","Newest first"],["old","Oldest first"]].map(([k,t])=>`<option value="${k}" ${k===sparkSort?"selected":""}>${t}</option>`).join("")}</select></div>
    <div id="ispbody" ${sparkFold?"hidden":""}><div class="isprow"><input id="isp" maxlength="${data.spark_max||200}" placeholder="Mama Mouse? Type a half-thought, Enter saves it" aria-label="New spark (Enter saves it)" autocomplete="off">
      <span id="ispmsg" role="status" aria-live="polite"></span></div>
    <input type="file" id="isppic" accept="image/png,image/jpeg,image/webp,image/gif" multiple hidden>
    <ul id="isplist" class="isplist"></ul><div id="ispdone"></div></div></section>`;
function setFold(on){
  sparkFold=on; store.set("sparksFold",on?"1":null);
  const b=$("#ispfold"); if(!b) return;
  b.setAttribute("aria-expanded",String(!on)); b.title=(on?"Open":"Fold away")+" the sparks";
  $("#ispbody").hidden=on; $("#ispsort").hidden=on; $("#ispn").hidden=!on; $("#isparks").classList.toggle("folded",on);
}
function sparkMeta(s){
  const t=n=>s.titles&&s.titles[n]!=null?esc(s.titles[n]):"(deleted)", bits=[esc(s.created)];
  if(s.grown!=null) bits.push(`grown into <a href="#" data-spgo="${s.grown}">idea #${s.grown} ${t(s.grown)}</a>`);
  if((s.links||[]).length) bits.push("goes with "+s.links.map(n=>`<a href="#" data-spgo="${n}">#${n} ${t(n)}</a><button class="x" data-spunlink="${s.id}" data-idea="${n}" title="Take off the link to #${n}" aria-label="Unlink idea #${n}">${ic("x",11)}</button>`).join(", "));
  if((s.requests||[]).length) bits.push("pitched (request "+s.requests.map(n=>"#"+n).join(", ")+")");
  if(s.dropped) bits.push("dropped "+esc(s.dropped));
  return bits.join(" &middot; ");
}
// Merge (#102): another spark (a duplicate) into this one; its text, the other's or both (ideas.merge_sparks)
const cut=(t,n)=>t.length>n?t.slice(0,n-1)+"\u2026":t;
function mergeHtml(s){
  const others=(ideaData.sparks||[]).filter(x=>x.id!==s.id).sort((a,b)=>(a.state!=="open")-(b.state!=="open")||b.id-a.id);
  if(!others.length) return "";
  return `<details class="splink spmerge"><summary>Merge</summary><span class="splrow spmrow">
      <select data-spmsel="${s.id}" aria-label="The duplicate to merge into spark #${s.id}">${others.map(o=>`<option value="${o.id}">#${o.id} ${esc(cut(o.text,48))}${o.state==="open"?"":" (${o.state})"}</option>`).join("")}</select>
      <span class="spmhow" role="radiogroup" aria-label="Text to keep for spark #${s.id}">${[["keep","This text"],["other","The other's"],["join","Both"]].map(([v,t],k)=>
        `<label><input type="radio" name="spmh${s.id}" value="${v}" ${k?"":"checked"}> ${t}</label>`).join("")}</span>
      <button class="sm ghost" data-spmerge="${s.id}">Merge\u2026</button></span></details>`;
}
// pictures (#102; ideas.add_spark_pic, my-notes/spark_pics/): small thumbnails that open in the picture viewer
const PIC_TYPES=["image/png","image/jpeg","image/webp","image/gif"], PIC_MB=8;
function sparkPics(s){
  const L=s.pics||[]; if(!L.length) return "";
  return `<span class="sppics">${L.map((p,k)=>`<span class="sppic"><button type="button" class="sppicb" data-sppic="${s.id}" data-k="${k}" title="${esc(p.name||"Picture "+(k+1))}: open it big" aria-label="Open picture ${k+1} of spark #${s.id}${p.name?" ("+esc(p.name)+")":""}"><img src="${esc(p.url)}" alt="" loading="lazy"></button>
    <button type="button" class="x sppicx" data-spunpic="${s.id}" data-file="${esc(p.file)}" data-k="${k}" title="Remove this picture" aria-label="Remove picture ${k+1} from spark #${s.id}">${ic("x",11)}</button></span>`).join("")}</span>`;
}
function sparkItem(s,ideas){
  // Delete for good: dropped sparks only, and not one an idea still grew from (ideas.delete_spark refuses that)
  const held=s.grown!=null&&s.titles&&s.titles[s.grown]!=null;
  const acts=s.state==="dropped"?`<button class="sm ghost" data-spback="${s.id}" aria-label="Bring back spark #${s.id}">${ic("redo",12)} Bring back</button>${held?"":`
      <button class="sm ghost" data-spdel="${s.id}" title="Delete it for good (no undo)" aria-label="Delete spark #${s.id} for good">${ic("trash",12)} Delete for good</button>`}`
    :s.state==="grown"?"":`<button class="sm ghost" data-sppin="${s.id}" aria-pressed="${!!s.pinned}" title="${s.pinned?"Unpin it":"Pin it to the top of the list"}" aria-label="${s.pinned?"Unpin":"Pin"} spark #${s.id}">${ic("pin",12)} ${s.pinned?"Unpin":"Pin"}</button>
      <button class="sm" data-spgrow="${s.id}" title="Open New idea with this spark filled in">${ic("bulb",12)} Grow</button>
      <details class="splink"><summary>Link</summary><span class="splrow"><select data-spsel="${s.id}" aria-label="Idea for spark #${s.id}">${ideas.map(i=>`<option value="${i.id}">#${i.id} ${esc(i.title)}</option>`).join("")}</select>
        <button class="sm ghost" data-splink="${s.id}">Link it</button></span></details>
      ${mergeHtml(s)}
      <button class="sm ghost" data-sppicadd="${s.id}" title="Add a picture (PNG, JPG, WebP or GIF, up to ${PIC_MB} MB)" aria-label="Add a picture to spark #${s.id}">${ic("image",12)} Picture</button>
      <button class="sm ghost" data-sppitch="${s.id}" title="Ask the assistant for pitches with this as the theme">${ic("chat",12)} Pitch from this</button>
      <button class="sm ghost" data-spdrop="${s.id}" title="Drop it (you can undo)" aria-label="Drop spark #${s.id}">${ic("x",12)} Drop</button>`;
  const pin=s.state==="open"&&s.pinned?`<span class="sppin" title="Pinned ${esc(s.pinned)}">${ic("pin",12)}<span class="vh">Pinned: </span></span>`:"";
  return `<li class="spk st-${s.state}${pin?" pinned":""}" id="spark-${s.id}"><span class="spt">${pin}<b>${esc(s.text)}</b><small>#${s.id} &middot; ${sparkMeta(s)}</small>${sparkPics(s)}</span>
    <span class="spacts">${acts}</span></li>`;
}
function renderSparks(){
  const list=$("#isplist"); if(!list||!ideaData) return;
  const L=ideaData.sparks||[], done=L.filter(s=>s.state!=="open").sort(sparkOrder);
  const n=$("#ispn"); if(n) n.textContent=foldCount(openSparks(ideaData));
  const open=L.filter(s=>s.state==="open").sort((a,b)=>(!!b.pinned-!!a.pinned)||sparkOrder(a,b));   // pinned on top
  const ideas=[...ideaData.ideas].sort((a,b)=>b.id-a.id);
  list.innerHTML=open.map(s=>sparkItem(s,ideas)).join("");
  list.hidden=!open.length;
  const dl=$("#ispdone .isplist"), dtop=dl?dl.scrollTop:0;      // the folded list is made new: keep where it was
  $("#ispdone").innerHTML=done.length?`<details class="spdone" ${sparkDoneOpen?"open":""}><summary>Grown and dropped (${done.length})</summary>
    <ul class="isplist">${done.map(s=>sparkItem(s,ideas)).join("")}</ul></details>`:"";
  const box=$("#isparks"), spark=id=>L.find(s=>s.id===id);
  const d=box.querySelector(".spdone"); if(d){d.ontoggle=()=>{sparkDoneOpen=d.open}; d.querySelector(".isplist").scrollTop=dtop}
  box.querySelectorAll("[data-spgo]").forEach(a=>a.onclick=e=>{e.preventDefault(); gotoIdea(a.dataset.spgo)});
  box.querySelectorAll("[data-spgrow]").forEach(b=>b.onclick=()=>{const s=spark(+b.dataset.spgrow); if(!s) return;
    ideaGrow=s.id; const town=/^in this (town|world)\b/i.test(s.text);
    $("#it").value=""; $("#ir").value=town?s.text:""; $("#in").value=town?"":s.text;
    $("#igrow").hidden=false; $("#igrow").innerHTML=`${ic("star",13)} Growing spark #${s.id}: <b>${esc(s.text)}</b>. Give it a title and a rule.`;
    ideaForm=true; $("#iform").hidden=false; $("#iform").scrollIntoView({block:"nearest",behavior:"auto"}); $("#it").focus()});
  box.querySelectorAll("[data-sppitch]").forEach(b=>b.onclick=()=>{const s=spark(+b.dataset.sppitch); if(!s) return;
    pitchSpark=s.id; pitchForm=true; $("#pform").hidden=false; $("#ptheme").value=s.text;
    $("#pspark").hidden=false; $("#pspark").textContent="From spark #"+s.id+": the theme is its text (change it if you like).";
    sparkFocus($("#pcount"))});
  box.querySelectorAll("[data-splink]").forEach(b=>b.onclick=async()=>{const id=+b.dataset.splink, v=+$(`[data-spsel="${id}"]`).value;
    if(await sparkPost({action:"spark_link",id,idea:v})){$("#ispmsg").textContent=`Spark #${id} goes with idea #${v}.`; const f=$(`[data-spgrow="${id}"]`); sparkFocus(f)}});
  box.querySelectorAll("[data-spunlink]").forEach(b=>b.onclick=async()=>{const id=+b.dataset.spunlink, n=+b.dataset.idea;
    if(await sparkPost({action:"spark_unlink",id,idea:n})){$("#ispmsg").textContent=`Spark #${id} no longer goes with idea #${n}.`; sparkFocus($("#isp"))}});
  box.querySelectorAll("[data-spdrop]").forEach(b=>b.onclick=async()=>{const id=+b.dataset.spdrop;
    if(!await sparkPost({action:"spark_drop",id})) return;
    $("#ispmsg").innerHTML=`Spark #${id} dropped. <button class="sm ghost" id="ispundo">Undo</button>`;
    $("#ispundo").onclick=async()=>{if(await sparkPost({action:"spark_back",id})){$("#ispmsg").textContent=`Spark #${id} is back.`; const g=$(`[data-spgrow="${id}"]`); sparkFocus(g||$("#isp"))}};
    sparkFocus($("#ispundo"))});
  // pin / unpin: the spark moves; focus stays on its (renamed) button
  box.querySelectorAll("[data-sppin]").forEach(b=>b.onclick=async()=>{const id=+b.dataset.sppin, on=b.getAttribute("aria-pressed")!=="true";
    if(!await sparkPost({action:on?"spark_pin":"spark_unpin",id})) return;
    $("#ispmsg").textContent=on?`Spark #${id} pinned to the top.`:`Spark #${id} unpinned.`;
    const f=$(`[data-sppin="${id}"]`); sparkFocus(f)});
  // pictures: the shared file picker for "Picture", the viewer for a thumbnail, "are you sure?" before removing one
  box.querySelectorAll("[data-sppicadd]").forEach(b=>b.onclick=()=>{const f=$("#isppic"); f.dataset.spark=b.dataset.sppicadd; f.value=""; f.click()});
  box.querySelectorAll("[data-sppic]").forEach(b=>b.onclick=()=>{const s=spark(+b.dataset.sppic); if(!s) return;
    S.gallery=s.pics.map(p=>p.url); S.caps=s.pics.map((p,k)=>`Spark #${s.id}: ${s.text}${s.pics.length>1?` (${k+1} of ${s.pics.length})`:""}`); openLb(+b.dataset.k)});
  box.querySelectorAll("[data-spunpic]").forEach(b=>b.onclick=async()=>{const id=+b.dataset.spunpic, k=+b.dataset.k;
    if(!await askSure(`Remove picture ${k+1} from spark #${id}?`,"The picture is deleted from <code>my-notes/spark_pics/</code>. This can't be undone.","Yes, remove it")) return;
    if(!await sparkPost({action:"spark_unpic",id,file:b.dataset.file})) return;
    $("#ispmsg").textContent=`Picture removed from spark #${id}.`;
    const li=document.getElementById("spark-"+id), f=li&&(li.querySelectorAll("[data-sppic]")[Math.max(0,k-1)]||li.querySelector("button"));
    sparkFocus(f&&!f.closest("details:not([open])")?f:$("#isp"))});
  // merge: asked first (what the kept one gets, and that the other is deleted), then focus on the kept spark
  box.querySelectorAll("[data-spmerge]").forEach(b=>b.onclick=async()=>{const id=+b.dataset.spmerge, s=spark(id),
      o=spark(+$(`[data-spmsel="${id}"]`).value); if(!s||!o) return;
    const how=(box.querySelector(`input[name="spmh${id}"]:checked`)||{}).value||"keep";
    const text=how==="keep"?s.text:how==="other"?o.text:s.text+" / "+o.text;
    const gets=[o.grown!=null&&s.grown==null?`the idea it grew into (#${o.grown})`:"", (o.links||[]).length?"its links":"",
      (o.requests||[]).length?"its pitch requests":"", (o.pics||[]).length?"its pictures":"", o.pinned&&!s.pinned?"its pin":""].filter(Boolean);
    if(!await askSure(`Merge spark #${o.id} into #${id}?`,`Spark #${id} keeps the text <b>${esc(text)}</b>${gets.length?" and gets "+gets.join(", "):""}.
        Then spark #${o.id} <b>${esc(o.text)}</b> is deleted. This can't be undone.`,"Yes, merge them")) return;
    if(!await sparkPost({action:"spark_merge",id,other:o.id,how})) return;
    $("#ispmsg").textContent=`Spark #${o.id} merged into #${id}.`;
    const li=document.getElementById("spark-"+id), f=li&&!li.closest("details:not([open])")&&(li.querySelector("[data-spgrow]")||li.querySelector("button"));
    sparkFocus(f||$("#isp"))});
  box.querySelectorAll("[data-spback]").forEach(b=>b.onclick=async()=>{const id=+b.dataset.spback;
    if(await sparkPost({action:"spark_back",id})){$("#ispmsg").textContent=`Spark #${id} is back.`; const g=$(`[data-spgrow="${id}"]`); sparkFocus(g||$("#isp"))}});
  // after a delete, focus goes to the next folded spark (or the one before, the fold's summary, then the box)
  box.querySelectorAll("[data-spdel]").forEach(b=>b.onclick=async()=>{const id=+b.dataset.spdel, s=spark(id); if(!s) return;
    const np=(s.pics||[]).length;
    if(!await askSure(`Delete spark #${id} for good?`,`Spark #${id} <b>${esc(s.text)}</b>${np?` and its ${np} picture${np===1?"":"s"} are`:" is"} deleted.
        This can't be undone.`,"Yes, delete it")) return;
    const at=done.findIndex(x=>x.id===id);
    if(!await sparkPost({action:"spark_delete",id})) return;
    $("#ispmsg").textContent=`Spark #${id} deleted for good.`;
    const rows=[...$("#ispdone").querySelectorAll("li.spk")], li=rows[Math.min(at,rows.length-1)];
    const f=li&&li.querySelector("button"), sum=$("#ispdone summary");
    sparkFocus(f||sum||$("#isp"))});
}
function wireSparks(){
  const inp=$("#isp");
  $("#isppic").onchange=async e=>{const inp=e.target, id=+inp.dataset.spark, files=[...inp.files], msg=$("#ispmsg"); inp.value="";
    let added=0; const bad=[];                       // every file that wasn't added, and why, in one message
    for(const f of files){
      if(!PIC_TYPES.includes(f.type)){bad.push(`${f.name}: not a PNG, JPG, WebP or GIF`); continue}
      if(f.size>PIC_MB*1048576){bad.push(`${f.name}: ${(f.size/1048576).toFixed(1)} MB, ${PIC_MB} MB at most`); continue}
      msg.textContent=`Adding ${f.name}...`;
      const data=await new Promise(res=>{const rd=new FileReader(); rd.onload=()=>res(String(rd.result).split(",")[1]||""); rd.onerror=()=>res(""); rd.readAsDataURL(f)});
      let r; try{r=await fetch("/api/ideas/spark-pic",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify({id,name:f.name,data})})}
      catch(err){bad.push(`${f.name}: could not save (${err})`); break}
      if(!r.ok){bad.push(`${f.name}: ${await r.text()}`); continue}
      ideaData=await r.json(); added++;
    }
    if(added){renderSparks(); renderIdeas()}
    msg.textContent=(added?`Added ${added} picture${added===1?"":"s"} to spark #${id}.`:"No picture added.")+(bad.length?" Not added: "+bad.join("; ")+".":"");
    const b=$(`[data-sppicadd="${id}"]`); sparkFocus(b||$("#isp"))};
  $("#ispfold").onclick=()=>{setFold(!sparkFold); if(!sparkFold) sparkFocus($("#isp"))};   // opened: straight to the box
  $("#ispsort").onchange=e=>{sparkSort=e.target.value==="old"?"old":"new"; store.set("sparkSort",sparkSort); renderSparks(); $("#isplist").scrollTop=0};   // the new order from its top
  inp.onkeydown=async e=>{if(e.key!=="Enter"||e.isComposing) return; e.preventDefault();
    const t=inp.value.trim(); if(!t){$("#ispmsg").textContent="Type a half-thought first."; return}
    if(await sparkPost({action:"spark",text:t})){inp.value=""; const s=(ideaData.sparks||[])[0]; $("#ispmsg").textContent=s?`Saved spark #${s.id}.`:"Saved.";
      if(s) showInList(document.getElementById("spark-"+s.id))}};   // the new one shows, focus stays in the box
  renderSparks();
}
async function showIdeas(data){
  S.current=null; setNav("ideas"); if(!data) loadList();
  data=ideaData=data||await (await fetch("/api/ideas")).json();
  if(!location.hash.startsWith("#@ideas")) return;            // moved on while loading
  const nNext=data.ideas.filter(i=>i.status==="next").length;
  $("#main").innerHTML=`<div class="page"><div class="phead"><div><h1>Ideas</h1>
      <p class="sub"><b>${data.ideas.length}</b> idea${data.ideas.length===1?"":"s"}, <b>${nNext}</b> up next. Each is checked against your
      videos and the other ideas, so repeats stand out.</p></div><div class="grow"></div>
      <div class="pacts"><button id="ipitch" class="ghost" title="Ask the assistant for a batch of new pitches">${ic("chat",15)} Pitch me ideas</button><button id="inew">${ic("plus",15)} New idea</button></div></div>
    ${labOn("sparks")?sparksHtml(data):""}${pitchFormHtml(data)}<div id="preq"></div><div id="istills"></div>
    <section id="iform" class="iform" ${ideaForm||!data.ideas.length?"":"hidden"}><h3 aria-level="2" class="wic"><span class="sic">${ic("bulb",16)}</span>New idea</h3>
      <p class="note igrow" id="igrow" hidden></p><div class="idea-form">
      <input id="it" placeholder="Title, e.g. Lost Socks"><input id="ir" placeholder="The rule: In this town, ...">
      ${pitchInputs("n",{})}
      ${forInput('id="ifor"',{})}
      <textarea id="in" rows="3" placeholder="Notes: loophole, hook, who's in danger, ending..."></textarea>
      <span class="trow" style="margin:0"><button id="iadd">Add idea</button><button id="icancel" class="ghost">Cancel</button></span></div></section>
    <div class="tbar"><div class="seg" id="itabs"></div><span class="grow"></span>
      <select id="icf" class="isort" title="Pitch card: show only..." aria-label="Pitch card: show only">${Object.entries(ICF).filter(([k])=>k!=="links"||labOn("sparks")).map(([k,v])=>`<option value="${k}" ${k===curCF()?"selected":""}>${v[0]}${k==="links"&&labBadge("sparks")?" \u{1F9EA}":""}</option>`).join("")}</select>
      <select id="isort" class="isort" title="Order inside each group" aria-label="Order inside each group">${Object.entries(ISORT).map(([k,v])=>`<option value="${k}" ${k===ideaSort?"selected":""}>${v[0]}</option>`).join("")}</select>
      <div class="seg iview-seg" id="iviews">${[["list","list","List: one row each"],["cards","grid","Cards: everything shown"]].map(([k,icn,t])=>
        `<a href="#" data-v="${k}" class="${k===ideaView?"on":""}" title="${t}">${ic(icn,15)}</a>`).join("")}</div>
      <div class="isearch">${ic("search",15)}<input type="search" id="iq" placeholder="Search ideas" value="${esc(ideaQ)}" spellcheck="false"></div></div>
    <div id="ilist"></div>
    <datalist id="iseasons">${(data.seasons||[]).map(s=>`<option value="${esc(s.key)}">${esc(s.label)}</option>`).join("")}</datalist></div>`;
  const ungrow=()=>{if(ideaGrow==null) return; ideaGrow=null; $("#igrow").hidden=true; $("#ir").value=""; $("#in").value=""};
  const form=on=>{ideaForm=on; $("#iform").hidden=!on; if(on) $("#it").focus()};
  $("#inew").onclick=()=>{ungrow(); form(true)}; $("#icancel").onclick=()=>{ungrow(); form(false)};
  wirePitchForm(); if(labOn("sparks")) wireSparks();   // Labs (#107): off, no Sparks section
  $("#iadd").onclick=()=>{const t=$("#it").value.trim(); if(!t) return $("#it").focus(); ideaForm=false;
    const spark=ideaGrow; ideaGrow=null;
    ideaPost({action:"add",title:t,rule:$("#ir").value,notes:$("#in").value,for:$("#ifor").value,...pitchValues("n"),
      ...(spark!=null?{spark}:{})},true)};
  $("#iq").oninput=e=>{ideaQ=e.target.value; renderIdeas()};
  $("#isort").onchange=e=>{ideaSort=e.target.value; store.set("ideaSort",ideaSort); renderIdeas()};
  $("#icf").onchange=e=>{ideaCF=e.target.value; store.set("ideaCF",ideaCF); renderIdeas()};
  $("#iviews").querySelectorAll("[data-v]").forEach(a=>a.onclick=e=>{e.preventDefault(); ideaView=a.dataset.v; store.set("ideaView",ideaView);
    $("#iviews").querySelectorAll("[data-v]").forEach(x=>x.classList.toggle("on",x===a)); renderIdeas()});
  renderIdeas(); renderRequests(); pollStills();
  if(S.ideaJump){
    const id=S.ideaJump; S.ideaJump=null;
    requestAnimationFrame(()=>ideaShow(id));
    return;
  }
  // a request's pitches arrived since the last visit: jump to the first of them, once per request and count
  const jumped=store.get("pitchJumped")||"", arrived=(data.requests||[]).filter(r=>r.made.length&&!jumped.split(",").includes(r.id+":"+r.made.length));
  if(arrived.length){
    store.set("pitchJumped",[...jumped.split(",").filter(Boolean),...arrived.map(r=>r.id+":"+r.made.length)].slice(-40).join(","));
    const first=Math.min(...arrived.flatMap(r=>r.made.map(m=>m.id)));
    requestAnimationFrame(()=>{if(!document.getElementById("idea-"+first)){S.ideaF=""; renderIdeas()} ideaShow(first)});
  }
}
// ---- Pitch me ideas (#42 step 3): the dashboard can't call Claude, so it saves a request (ideas.request_pitch) that
// the assistant picks up at its next session start (the SessionStart hook runs `ideas requests --for-assistant`) or
// when told "pitch"; each pitch it saves with --request counts towards it, and the request is done at its count.
function pitchFormHtml(data){
  const order={next:0,maybe:1,new:2,used:3}, live=data.ideas.filter(i=>i.status in order)
    .sort((a,b)=>order[a.status]-order[b.status]||b.id-a.id);
  return `<section id="pform" class="iform" ${pitchForm?"":"hidden"}><h3 aria-level="2" class="wic"><span class="sic">${ic("chat",16)}</span>Pitch me ideas</h3>
    <p class="note">The assistant writes them, checks each one for repeats and saves them here with their pitch lines and a
      guessed pitch card. It picks this up the next time you start it in this folder, or when you tell it "pitch".</p>
    <p class="note igrow" id="pspark" role="status" ${pitchSpark!=null?"":"hidden"}>${pitchSpark!=null?"From spark #"+pitchSpark:""}</p>
    <div class="pform-grid">
      <label><span>How many <small>(${data.req_min||1}-${data.req_max||10})</small></span><input type="number" id="pcount" min="${data.req_min||1}" max="${data.req_max||10}" step="1" value="${pitchN}" style="width:5em"></label>
      <label><span>A theme or setting <small>(optional)</small></span><input id="ptheme" maxlength="200" placeholder="school, winter, a horror one..."></label>
      <label><span>Riff on an idea <small>(optional)</small></span><select id="plike"><option value="">None</option>${live.map(i=>
        `<option value="${i.id}">#${i.id} ${esc(i.title)}${i.status==="used"?" (made)":""}</option>`).join("")}</select></label>
    </div>
    <span class="trow"><button id="psend">${ic("chat",15)} Ask for ideas</button><button id="pcancel" class="ghost">Cancel</button></span></section>`;
}
function wirePitchForm(){
  const f=$("#pform"), show=on=>{pitchForm=on; f.hidden=!on; if(on) $("#ptheme").focus()};
  const unspark=()=>{if(pitchSpark==null) return; pitchSpark=null; $("#pspark").hidden=true; $("#ptheme").value=""};
  $("#ipitch").onclick=()=>{unspark(); show(f.hidden)}; $("#pcancel").onclick=()=>{unspark(); show(false)};
  const n=$("#pcount"), lo=+n.min, hi=+n.max;
  n.oninput=()=>{const v=+n.value; if(Number.isInteger(v)&&v>=lo&&v<=hi) pitchN=v};   // kept for the next time it opens
  $("#psend").onclick=()=>{const v=n.value.trim()===""?NaN:+n.value;
    if(!Number.isInteger(v)||v<lo||v>hi){alert("How many pitches: a whole number from "+lo+" to "+hi+"."); n.focus(); return}
    pitchN=v; pitchForm=false; const like=$("#plike").value, spark=pitchSpark; pitchSpark=null;
    ideaPost({action:"pitch",count:pitchN,theme:$("#ptheme").value,like:like?+like:null,...(spark!=null?{spark}:{})},true)};
}
function renderRequests(){
  const box=$("#preq"); if(!box) return;
  const links=r=>r.made.map(m=>`<a href="#" data-pgoto="${m.id}">#${m.id} ${esc(m.title)}</a>`).join(", ");
  box.innerHTML=(ideaData.requests||[]).map(r=>r.status==="waiting"
    ?`<div class="preq wait">${ic("clock",15)}<span><b>Waiting for the assistant:</b> ${esc(r.text)}
        <small>asked ${esc(r.created)}${r.made.length?`; ${r.made.length} of ${r.count} in so far: ${links(r)}`:""}</small><br>
        <small>Start the assistant in this folder and it'll offer to write them, or tell it "pitch".</small></span>
        <button class="sm ghost" data-preqx="${r.id}" title="Cancel this request">Take it back</button></div>`
    :`<div class="preq done">${ic("check",15)}<span><b>Your pitches are in:</b> ${esc(r.text)}<br>${links(r)||"<small>(none saved)</small>"}</span>
        <button class="sm ghost" data-preqok="${r.id}" title="Hide this">Got it</button></div>`).join("");
  // hide the banner at once; the save (which rebuilds the whole ideas list) follows
  const gone=(b,body)=>{b.closest(".preq").remove(); ideaData.requests=(ideaData.requests||[]).filter(r=>r.id!==body.id); ideaPost(body)};
  box.querySelectorAll("[data-preqx]").forEach(b=>b.onclick=()=>{if(confirm("Take back this pitch request?")) gone(b,{action:"pitch_cancel",id:+b.dataset.preqx})});
  box.querySelectorAll("[data-preqok]").forEach(b=>b.onclick=()=>gone(b,{action:"pitch_seen",id:+b.dataset.preqok}));
  box.querySelectorAll("[data-pgoto]").forEach(a=>a.onclick=e=>{e.preventDefault(); const id=a.dataset.pgoto;
    if(!document.getElementById("idea-"+id)){S.ideaF=""; ideaQ=""; $("#iq").value=""; history.replaceState(null,"","#@ideas/all"); renderIdeas()}
    ideaShow(id)});
}
// scroll to an idea and flash it: opens the dropped group and (list view) its row
function ideaShow(id){
  if(ideaView==="list"&&!ideaOpen.has(+id)){ideaOpen.add(+id); renderIdeas()}
  const t=document.getElementById("idea-"+id); if(!t) return;
  const d=t.closest("details"); if(d&&!d.open){d.open=true; ideaDropOpen=true}
  flash(t,"center");
}
const freshTag=i=>freshIds().has(i.id)?`<span class="ifresh" title="Just pitched${i.batch?" ("+esc(i.batch)+")":""}, for your Pitch me ideas request">new pitch</span>`:"";
const stillTag=i=>i.pic&&i.pic.state==="ready"?`<span title="Has a first-frame still">${ic("image",12)}</span>`
  :i.pic&&i.pic.state==="missing"?`<span class="dim" title="No still: needs ${esc(i.pic.missing.join(", "))}">${ic("image",12)}?</span>`:"";
function ideaRow(i,statuses){
  const sim=(i.similar||[]).length, refs=(i.refs||[]).length, open=ideaOpen.has(i.id);
  return `<div class="irw st-${i.status}${open?" open":""}${freshIds().has(i.id)?" fresh":""}" id="idea-${i.id}">
    <div class="irow">
      <i class="sdot st-${i.status}"></i><span class="iid">#${i.id}</span>
      <button type="button" class="it" data-row="${i.id}" aria-expanded="${open}" title="${esc(i.rule||i.title)}"><b>${esc(i.title)}</b>${i.rule?`<span>${esc(i.rule)}</span>`:""}</button>
      <span class="iflags">${freshTag(i)}${stillTag(i)}${dateTag(i)}${cardBadge(i)}${sim?`<span class="rep" title="Repeats ${sim} other${sim===1?"":"s"}: ${esc((i.similar||[]).map(s=>(s.kind==="video"?s.name:"#"+s.id)+" ("+(s.how||"same idea")+")").join(", "))}">${ic("alert",12)} ${sim}</span>`:""}
        ${refs?`<span title="${refs} look-alike${refs===1?"":"s"} online">${ic("ext",12)} ${refs}</span>`:""}
        ${labOn("sparks")&&(i.linked||[]).length?`<span title="Links: ${esc(i.linked.map(d=>d.label+" #"+d.id).join(", "))}">${ic("link",12)} ${i.linked.length}</span>`:""}
        ${i.video?`<span class="made" title="Made as ${esc(i.video)}">${ic("film",12)}</span>`:""}</span>
      <span class="idate">${esc(i.created||"")}</span>
      <select class="stsel st-${i.status}" data-st="${i.id}" title="Status" aria-label="Status of idea #${i.id}">${statuses.map(s=>`<option value="${s}" ${s===i.status?"selected":""}>${ISTL[s]||s}</option>`).join("")}</select>
      <span class="chev">${ic("chevr",14)}</span></div>
    ${open?ideaCard(i,statuses,true):""}</div>`;
}
// the sparks an idea grew from or goes with (#102): "grew from spark #3", "sparks #5, #6" (their text on hover)
function sparkFoot(i){
  const txt=n=>{const s=(ideaData.sparks||[]).find(x=>x.id===n); return s?esc(s.text):"(gone)"};
  const a=n=>`<a href="#" data-gospark="${n}" title="${txt(n)}">#${n}</a>`;
  const t=(i.spark!=null?` &middot; grew from spark ${a(i.spark)}`:"")+((i.sparks||[]).length?` &middot; spark${i.sparks.length===1?"":"s"} ${i.sparks.map(a).join(", ")}`:"");
  return t&&t+" "+labBadge("sparks");
}
function ideaCard(i,statuses,inRow){
  const sim=i.similar||[], yt="https://www.youtube.com/results?search_query="+encodeURIComponent('"in this town" '+(i.rule||i.title).replace(/^in this (town|world),?\s*/i,""));
  return `<article class="idea st-${i.status}${!inRow&&freshIds().has(i.id)?" fresh":""}"${inRow?"":` id="idea-${i.id}"`}>
    <div class="ih">${inRow?`${freshTag(i)}<span class="grow"></span>`:`<span class="iid">#${i.id}</span><h3>${esc(i.title)}</h3>${freshTag(i)}<span class="grow"></span>
      <select class="stsel st-${i.status}" data-st="${i.id}" title="Status" aria-label="Status of idea #${i.id}">${statuses.map(s=>`<option value="${s}" ${s===i.status?"selected":""}>${ISTL[s]||s}</option>`).join("")}</select>`}
      <button class="sm ghost ib" data-edit="${i.id}" title="Edit title, rule and notes">${ic("pencil",14)}</button>
      <button class="sm ghost ib" data-del="${i.id}" title="Delete">${ic("trash",14)}</button></div>
    <div class="iview" id="iview-${i.id}"><div class="ishow">${stillFig(i)}<div class="ishow-t">${i.rule?`<p class="rule">${esc(i.rule)}</p>`:""}${dateLine(i)}${pitchLines(i)}</div></div>
      ${i.notes?`<div class="inotes">${esc(i.notes)}</div><a href="#" class="imore" hidden>Show more</a>`:""}</div>
    <div class="idea-form iedit" id="iedit-${i.id}" style="display:none">
      <input data-et="${i.id}" value="${esc(i.title)}" placeholder="Title">
      <input data-er="${i.id}" value="${esc(i.rule||"")}" placeholder="The rule: In this town, ...">
      ${pitchInputs(i.id,i)}
      ${forInput(`data-ef="${i.id}"`,i)}
      <textarea data-en="${i.id}" rows="5" placeholder="Notes: loophole, hook, who's in danger, ending...">${esc(i.notes||"")}</textarea>
      <span class="trow" style="margin:0"><button class="sm" data-esave="${i.id}">Save</button><button class="sm ghost" data-ecancel="${i.id}">Cancel</button></span></div>
    ${["same idea","same rule"].map(how=>{const L=sim.filter(s=>(s.how||"same idea")===how); return L.length?`<div class="sim">${ic("alert",13)}<span>${how==="same idea"?"The same idea as":"The same rule, in a new setting, as"} ${L.map(s=>s.kind==="video"
      ?`<a href="#${esc(s.name)}" title="both: ${esc(s.shared.join(", "))}">the video ${esc(s.name)}</a>`
      :`<a href="#" data-goto="${s.id}" title="both: ${esc(s.shared.join(", "))}">${esc(s.name)}</a>${s.status==="dropped"?" (dropped)":""}`).join(", ")}</span></div>`:""}).join("")}
    ${(i.refs||[]).length?`<div class="refs"><span>Look-alikes online:</span>${i.refs.map(r=>`<span class="ref"><a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.title||r.url)}</a><button class="x" data-unref="${i.id}" data-url="${esc(r.url)}" title="Remove">${ic("x",11)}</button></span>`).join("")}</div>`:""}
    ${labOn("sparks")?linksHtml(i):""}
    ${pitchCard(i)}
    ${!i.video&&i.status!=="dropped"?makeHtml(i):""}
    <div class="ifoot"><span>${esc(i.created)} &middot; ${i.source==="you"?"your idea":i.source==="pitch"?`pitched${i.batch?" in the batch of "+esc(i.batch):""}${i.request?` (request #${i.request})`:""}`:"pitched by the assistant"}${i.video?` &middot; made as <a href="#${esc(i.video)}">${esc(i.video)}</a>`:""}${labOn("sparks")?sparkFoot(i):""}</span>
      <span class="grow"></span>
      <details class="addref"><summary>Cross-reference</summary><div class="refform">
        <a class="yt" target="_blank" rel="noopener noreferrer" href="${yt}">Search YouTube ${ic("ext",12)}</a>
        <input data-ru="${i.id}" placeholder="Paste a look-alike link (https://...)"><input data-rt="${i.id}" placeholder="What it does (optional)">
        <button class="sm" data-addref="${i.id}">Add</button></div></details>
      ${labOn("sparks")?linkForm(i):""}</div>
  </article>`;
}
// ---- links between ideas (#102 step 2; ideas.link, saved once on the idea it reads from): the card lists them from
// both ends in its own words (i.linked), a click goes to the other idea. The assistant's guesses say so and can be
// kept; the links the backlog already knows (i.suggest: a request's riff, a grown spark, the repeat check's same
// rule) wait for a yes or a no. Taking one off or saying no is remembered, so it isn't suggested again. An idea with
// no links and nothing to check shows only the footer's Link fold.
const LSRC={like:"its pitch request riffed on it",spark:"from a spark",repeat:"the repeat check"};
const lkind=k=>(ideaData.link_kinds||[]).find(x=>x.key===k)||{label:k,back:k};
function linksHtml(i){
  const L=i.linked||[], G=i.suggest||[]; if(!L.length&&!G.length) return "";
  const go=(id,t)=>`<a href="#" data-lgo="${id}" title="Go to idea #${id}">#${id} ${esc(t)}</a>`;
  const pair=d=>d.out?`data-a="${i.id}" data-b="${d.id}"`:`data-a="${d.id}" data-b="${i.id}"`;
  return (L.length?`<div class="refs ilinks" data-links="${i.id}"><span>${ic("link",12)} Links ${labBadge("sparks")}:</span>${L.map(d=>`<span class="ref ilink">${esc(d.label)}&nbsp;${go(d.id,d.title)}${d.status==="dropped"?" (dropped)":""}${d.note?` <small>&ldquo;${esc(d.note)}&rdquo;</small>`:""}${d.src?` <small class="dim" title="Where it came from">(${esc(LSRC[d.src]||d.src)})</small>`:""}
      ${d.by==="agent"?`<span class="pguess" title="The assistant's guess: keep it or take it off">guess</span><button class="sm ghost" data-lkeep="${i.id}" ${pair(d)} data-kind="${d.kind}" aria-label="Keep the link: ${esc(d.label)} idea #${d.id}">${ic("check",11)} Keep</button>`:""}<button class="x" data-lx="${i.id}" ${pair(d)} data-kind="${d.kind}" title="Take this link off" aria-label="Take off the link: ${esc(d.label)} idea #${d.id}">${ic("x",11)}</button></span>`).join("")}</div>`:"")
    +(G.length?`<div class="sim ilsug">${ic("link",13)}<span>Link these? ${labBadge("sparks")} ${G.map(s=>{const k=lkind(s.kind), lab=s.a===i.id?k.label:k.back;
      return `<span class="ilsg">${esc(lab)} ${go(s.other,s.title)} <small>(${esc(s.why)})</small>
        <button class="sm ghost" data-lyes="${i.id}" data-a="${s.a}" data-b="${s.b}" data-kind="${s.kind}" data-src="${esc(s.src)}" aria-label="Yes, link them: ${esc(lab)} idea #${s.other}">${ic("check",11)} Yes</button><button class="sm ghost" data-lno="${i.id}" data-a="${s.a}" data-b="${s.b}" data-kind="${s.kind}" aria-label="No, don't link: ${esc(lab)} idea #${s.other}">No</button></span>`}).join("")}</span></div>`:"");
}
// the footer's Link fold: this idea <kind> another one, with a note; the list of ideas is filled in when it opens
function linkForm(i){
  return `<details class="addref addlink" data-lform="${i.id}"><summary>Link ${labBadge("sparks")}</summary><div class="refform">
    <span class="dim">This idea</span><select data-lk="${i.id}" aria-label="Link kind for idea #${i.id}">${(ideaData.link_kinds||[]).map(k=>`<option value="${k.key}">${esc(k.label)}</option>`).join("")}</select>
    <select data-lt="${i.id}" aria-label="The idea to link #${i.id} to"></select>
    <input data-ln="${i.id}" maxlength="${ideaData.link_note_max||200}" placeholder="A note (optional): why they go together" aria-label="Note for the link">
    <button class="sm" data-ladd="${i.id}">Link</button></div></details>`;
}
function wireLinks(box){
  const back=(id,to)=>{const f=$(`#idea-${id} [data-lgo="${to}"]`)||$(`#idea-${id} [data-lform] summary`); if(f) f.focus()};
  box.querySelectorAll("[data-lgo]").forEach(a=>a.onclick=e=>{e.preventDefault(); gotoIdea(a.dataset.lgo)});
  box.querySelectorAll("[data-lform]").forEach(d=>d.ontoggle=()=>{if(!d.open) return; const id=+d.dataset.lform, sel=d.querySelector("[data-lt]");
    if(sel.options.length) return;
    sel.innerHTML=[...ideaData.ideas].filter(x=>x.id!==id).sort((a,b)=>b.id-a.id).map(x=>`<option value="${x.id}">#${x.id} ${esc(x.title)}${x.status==="dropped"?" (dropped)":""}</option>`).join("")});
  box.querySelectorAll("[data-ladd]").forEach(b=>b.onclick=async()=>{const id=+b.dataset.ladd, to=+$(`[data-lt="${id}"]`).value; if(!to) return;
    await ideaPost({action:"link",id,to,kind:$(`[data-lk="${id}"]`).value,note:$(`[data-ln="${id}"]`).value}); back(id,to)});
  box.querySelectorAll("[data-lkeep],[data-lyes]").forEach(b=>b.onclick=async()=>{const id=+(b.dataset.lkeep||b.dataset.lyes), a=+b.dataset.a, o=+b.dataset.b;
    await ideaPost({action:"link",id:a,to:o,kind:b.dataset.kind,...(b.dataset.src?{src:b.dataset.src}:{})}); back(id,a===id?o:a)});
  box.querySelectorAll("[data-lx],[data-lno]").forEach(b=>b.onclick=async()=>{const id=+(b.dataset.lx||b.dataset.lno);
    await ideaPost({action:"unlink",id:+b.dataset.a,to:+b.dataset.b,kind:b.dataset.kind}); back(id,0)});
}
function renderIdeas(){
  const data=ideaData, box=$("#ilist"); if(!data||!box) return;
  const active=document.activeElement;
  const status=box.contains(active)&&active.matches("[data-st]")?active.dataset.st:null;
  const sts=IST.filter(s=>data.statuses.includes(s)).concat(data.statuses.filter(s=>!IST.includes(s)));
  const cfk=curCF(), cf=(ICF[cfk]||ICF[""])[1];
  const q=ideaQ.toLowerCase().trim(), pool=data.ideas.filter(i=>cf(i)&&(!q||["#"+i.id,i.title,i.rule,i.notes,i.video,i.for,i.when&&i.when.label,...(data.fields||[]).map(f=>i[f.key])].join(" ").toLowerCase().includes(q)));
  $("#itabs").innerHTML=["",...sts].map(s=>`<a href="#@ideas/${s||"all"}" data-f="${s}" class="${s===S.ideaF?"on":""}">${s?`<i class="sdot st-${s}"></i>`:""}${s?ISTL[s]||s:"All"}
    <span class="n">${(s?pool.filter(i=>i.status===s):pool).length}</span></a>`).join("");
  const grid=L=>{L=[...L].sort((ISORT[ideaSort]||ISORT.new)[1]);
    return ideaView==="list"?`<div class="ilist">${L.map(i=>ideaRow(i,data.statuses)).join("")}</div>`
      :`<div class="igrid">${L.map(i=>ideaCard(i,data.statuses)).join("")}</div>`};
  const none=`<p class="note">${q||cfk?"No idea matches the search"+(cfk?" and the \u201c"+ICF[cfk][0].toLowerCase()+"\u201d filter":"")+".":"No ideas here yet. Add one, or ask the assistant for pitches; it saves them here."}</p>`;
  box.innerHTML=S.ideaF?(pool.some(i=>i.status===S.ideaF)?grid(pool.filter(i=>i.status===S.ideaF)):none)
    :sts.map(s=>{const L=pool.filter(i=>i.status===s); if(!L.length) return "";
      const head=`<i class="sdot st-${s}"></i>${ISTL[s]||s} <span class="n">${L.length}</span>`;
      return s==="dropped"&&!q&&!cfk?`<details class="igroup" id="idrop" ${ideaDropOpen?"open":""}><summary class="h2"><h2 class="h2in">${head}</h2></summary>${grid(L)}</details>`
        :`<div class="igroup"><h2 class="h2">${head}</h2>${grid(L)}</div>`}).join("")||none;
  // ---- wiring
  const clamp=()=>requestAnimationFrame(()=>box.querySelectorAll(".inotes").forEach(n=>{const m=n.nextElementSibling;
    if(m&&m.hidden&&n.clientHeight&&n.scrollHeight>n.clientHeight+8) m.hidden=false}));   // a hidden line is ~20px
  clamp();
  if($("#idrop")) $("#idrop").ontoggle=e=>{ideaDropOpen=e.target.open; clamp()};
  box.querySelectorAll(".imore").forEach(a=>a.onclick=e=>{e.preventDefault(); const n=a.previousElementSibling;
    a.textContent=n.classList.toggle("open")?"Show less":"Show more"});
  $("#itabs").querySelectorAll("[data-f]").forEach(a=>a.onclick=e=>{e.preventDefault(); S.ideaF=a.dataset.f;
    history.replaceState(null,"",a.getAttribute("href")); renderIdeas()});
  box.querySelectorAll("[data-row]").forEach(b=>{
    const row=b.closest(".irow"), id=+b.dataset.row;
    row.onclick=e=>{
      if(e.target.closest("select,a,input")||(e.target.closest("button")&&!b.contains(e.target))) return;
      const sel=window.getSelection();
      if(e.detail&&sel&&!sel.isCollapsed&&sel.containsNode(row,true)) return;
      ideaOpen.has(id)?ideaOpen.delete(id):ideaOpen.add(id); renderIdeas();
      box.querySelector(`[data-row="${id}"]`).focus({preventScroll:true});
    }});
  box.querySelectorAll("[data-st]").forEach(s=>s.onchange=()=>ideaPost({action:"update",id:+s.dataset.st,status:s.value}));
  box.querySelectorAll("[data-del]").forEach(b=>b.onclick=()=>{if(confirm("Delete idea #"+b.dataset.del+"?")) ideaPost({action:"delete",id:+b.dataset.del})});
  const editing=(id,on)=>{$("#iedit-"+id).style.display=on?"grid":"none"; $("#iview-"+id).style.display=on?"none":""};
  box.querySelectorAll("[data-edit]").forEach(b=>b.onclick=()=>{const id=b.dataset.edit; editing(id,$("#iedit-"+id).style.display==="none");
    $(`[data-et="${id}"]`).focus()});
  box.querySelectorAll("[data-ecancel]").forEach(b=>b.onclick=()=>{const id=b.dataset.ecancel, i=data.ideas.find(x=>x.id===+id);
    $(`[data-et="${id}"]`).value=i.title; $(`[data-er="${id}"]`).value=i.rule||""; $(`[data-en="${id}"]`).value=i.notes||"";
    $(`[data-ef="${id}"]`).value=i.for||"";
    (ideaData.fields||[]).forEach(f=>{const el=$(`[data-pf="${id}:${f.key}"]`); if(el) el.value=i[f.key]||""}); editing(id,false)});
  box.querySelectorAll("[data-esave]").forEach(b=>b.onclick=()=>{const id=b.dataset.esave, t=$(`[data-et="${id}"]`).value.trim();
    if(!t){$(`[data-et="${id}"]`).focus(); return alert("The title can't be empty")}
    ideaPost({action:"update",id:+id,title:t,rule:$(`[data-er="${id}"]`).value,notes:$(`[data-en="${id}"]`).value,
      for:$(`[data-ef="${id}"]`).value,...pitchValues(id)})});
  box.querySelectorAll("[data-addref]").forEach(b=>b.onclick=()=>{const id=b.dataset.addref, u=$(`[data-ru="${id}"]`), url=u.value.trim();
    if(!/^https?:\/\/\S+$/.test(url)){u.focus();return alert("Paste a link that starts with http:// or https://")}
    ideaPost({action:"ref",id:+id,url,title:$(`[data-rt="${id}"]`).value})});
  wireMake(box); wireLinks(box);
  box.querySelectorAll("[data-still]").forEach(b=>b.onclick=async()=>{b.disabled=true;
    const r=await stillPost("/api/ideas/stills",{id:+b.dataset.still}); if(r.error){b.disabled=false; alert(r.error)} renderStills(r)});
  box.querySelectorAll("[data-pcard]").forEach(d=>d.ontoggle=()=>{const id=+d.dataset.pcard; d.open?cardOpen.add(id):cardOpen.delete(id)});
  const cardOf=id=>(data.ideas.find(x=>x.id===id)||{}).card||{score:{},gates:{}};
  box.querySelectorAll("[data-pq]").forEach(b=>b.onclick=()=>{const id=+b.dataset.pq, n=+b.dataset.q, k=+b.dataset.qv, x=cardOf(id).score[n];
    cardOpen.add(id); ideaPost({action:"score",id,q:n,version:cardOf(id).version,v:x&&x.v===k&&x.by==="user"?null:k})});   // your answer clicked again = clear it
  box.querySelectorAll("[data-pg]").forEach(b=>b.onclick=()=>{const id=+b.dataset.pg, g=b.dataset.gate, v=b.dataset.gv||null, x=cardOf(id).gates[g];
    cardOpen.add(id); ideaPost({action:"gate",id,gate:g,v:v&&x&&x.v===v&&x.by==="user"?null:v})});
  box.querySelectorAll("[data-pns]").forEach(b=>b.onclick=()=>{const id=+b.dataset.pns; cardOpen.add(id);
    ideaPost({action:"needs",id,text:$(`[data-pn="${id}"]`).value})});
  box.querySelectorAll("[data-pn]").forEach(n=>n.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault(); $(`[data-pns="${n.dataset.pn}"]`).click()}});
  box.querySelectorAll("[data-pconfirm]").forEach(b=>b.onclick=()=>{const id=+b.dataset.pconfirm; cardOpen.add(id); ideaPost({action:"confirm",id})});
  box.querySelectorAll("[data-gospark]").forEach(a=>a.onclick=e=>{e.preventDefault(); const n=+a.dataset.gospark,
      s=(data.sparks||[]).find(x=>x.id===n), t=document.getElementById("spark-"+n); if(!s||!t) return;
    if(sparkFold) setFold(false);                    // a folded Sparks section opens to show it
    const d=t.closest("details"); if(d&&!d.open){d.open=true; sparkDoneOpen=true}
    flash(t,"center")});
  box.querySelectorAll("[data-unref]").forEach(b=>b.onclick=()=>ideaPost({action:"unref",id:+b.dataset.unref,url:b.dataset.url}));
  box.querySelectorAll("[data-goto]").forEach(a=>a.onclick=e=>{e.preventDefault(); const id="idea-"+a.dataset.goto;
    if(!document.getElementById(id)){S.ideaF=""; ideaQ=""; $("#iq").value=""; history.replaceState(null,"","#@ideas/all"); renderIdeas()}
    ideaShow(a.dataset.goto)});
  if(status!=null){
    const next=box.querySelector(`[data-st="${status}"]`);
    (next?.closest("details:not([open])")?.querySelector("summary")||next||$("#iq")).focus();
  }
}

export {ISTL, showIdeas};
