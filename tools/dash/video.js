// One video's page: beats, notes and approvals, script, pictures, planning, logs, check, renders and progress.

import {S, $, esc, store, ic, fmt, dur, md, smooth, userLevel, whenIdle} from "./core.js";
import {splitTitle, loadList} from "./list.js";
import {uploadHtml, scoreHtml, wireScore, compareHtml, wireUpload} from "./upload.js";
import {openLb} from "./lightbox.js";
import {dialog} from "./dialog.js";
import {selectBeat, stepVideo} from "./keys.js";
import {stageOpen} from "./stage.js";
import {manageButtons, wireManage} from "./manage.js";
import {scriptEditHtml, wireScriptEdit} from "./scriptedit.js";
import {vsettingsHtml, wireVsettings} from "./vsettings.js";
import {captionsHtml, wireCaptions} from "./captions.js";

let V=null;
// a video's stops at its level (#41, the server's video_stops()); an older server without them: every stop, as before
const stopsOf=v=>v.stops||(v.review_stages||[]).map(([k,l])=>({stage:k,label:l,approved:(v.review&&v.review.approved||{})[k]||null,
  skipped:null,waiting:false}));
const skipWords=s=>{const k=s.skipped||{};return (k.why||"the assistant checked it")+(k.score!=null?`, reviewer ${k.score}`:"");};
// #99: the music's sections, "synth bed from 0:00, music box from 0:06, ..." (the server's music_sections()): exact
// once the sound was mixed with them, else at each changing beat's start
const MUSIC_NAMES={library:"a track from your music folder",bed:"the soft synth bed",upbeat:"an upbeat synth",
  musicbox:"the music box",off:"no music"};
const musicName=l=>MUSIC_NAMES[l]||String(l).replace(/^assets\/music\//,"");
function musicLine(v){
  const M=v.music_sections||[]; if(!M.length) return "";
  const planned=M.some(m=>m.planned);
  return `<p class="note mline">${ic("music",13)} <b>Music:</b> ${M.map(m=>`${esc(musicName(m.label))} from ${m.t!=null?fmt(m.t):"?"}${m.beat!=null?` (beat ${m.beat})`:""}`).join(" &rarr; ")}${planned?". Planned from plan.json: the exact times show after the next sound mix (Captions &amp; mix again).":""}</p>`;
}
async function post(name,body){
  const r=await fetch("/api/review/"+encodeURIComponent(name),{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)});
  if(!r.ok) alert("Could not save: "+await r.text());
  return show(name,true);
}
function noteHtml(n,beatLink){
  const where=(n.beat!=null&&beatLink?`<a href="#" data-beat="${n.beat}">beat ${n.beat}</a>`:n.beat!=null?`beat ${n.beat}`:"whole video")
    +(n.t!=null?` &middot; <a href="#" data-pt="${n.t}" title="Play from here">${fmt(n.t)}</a>`:"")
    +(n.stage?` &middot; ${esc(n.stage)}`:"");
  return `<div class="nt ${n.status}"><div><small>#${n.id} &middot; ${where} &middot; ${esc(n.created)}</small>
    <div>${esc(n.text)}</div>${n.reply?`<div class="reply">&#8627; ${esc(n.reply)}</div>`:""}</div>
    <div class="nb">${n.status==="open"?`<button class="sm ghost" data-act="done" data-id="${n.id}">${ic("check",13)} Mark done</button>`
      :`<button class="sm ghost" data-act="open" data-id="${n.id}">Reopen</button>`}
      <button class="sm ghost" data-act="delete" data-id="${n.id}" title="Delete">${ic("x",13)}</button></div></div>`;
}
// ---- the video page: header, stage track and a "what's next" card; the player (with a strip of the beats) on the
// left, where it stays in view; tabs on the right (Beats first)
const VTABS=[["beats","Beats","list"],["notes","Notes & approvals","pencil"],["script","Script & voice","doc"],["pictures","Pictures","image"],
  ["upload","Upload","upload"],["planning","Planning","bulb"],["logs","Logs","term"]];
const STAGE_GO={preprod:["planning","s-preprod"],script:["script","s-script"],voice:["script","s-voice"],cast:["pictures","s-cast"],
  sets:["pictures","s-sets"],plan:["beats","s-beats"],board:["pictures","s-board"],final:[null,"vplayer"]};
const R2S={preprod:"preprod",voice:"voice",cast:"cast",sets:"sets",storyboard:"board",final:"final"};   // review stop -> stage
let vtab=store.get("vtab")||"beats", beatF="all", playingBeat=null;
// #41: the level shapes the page. A beginner gets the simple view (where the video is, the one next step, the
// player); the tabs wait under "Show everything" (remembered). Below advanced, Logs folds under "More".
const FOLDED={beginner:["logs"],intermediate:["logs"],advanced:[]};
const simpleView=()=>userLevel()==="beginner"&&!store.get("vfull");
function openFull(){const p=$(".vpage.simple"); if(p) p.classList.remove("simple");}   // this visit only
function unfold(){document.querySelectorAll(".vtabs .folded").forEach(a=>a.classList.remove("folded"));
  const m=$(".vtabs .vmore"); if(m) m.remove();}
function setTab(k,save=true){
  if(save) openFull();                             // a button that opens a tab shows the whole page
  const fa=document.querySelector(`.vtabs .folded[data-tab="${k}"]`); if(fa) unfold();
  if(!document.querySelector(`.vtabs [data-tab="${k}"]`)) k=document.querySelector(".vtabs [data-tab]")?.dataset.tab||"beats";
  document.querySelectorAll(".vtabs [data-tab]").forEach(a=>a.classList.toggle("on",a.dataset.tab===k));
  document.querySelectorAll(".pane").forEach(p=>p.hidden=p.dataset.pane!==k);
  if(save){vtab=k; store.set("vtab",k)}
}
function reveal(el){const p=el&&el.closest(".pane"); if(p) openFull(); if(p&&p.hidden) setTab(p.dataset.pane); return el}   // open its tab
function flash(el,block="start"){if(!el) return; reveal(el); el.scrollIntoView({behavior:smooth(),block});
  el.classList.add("flash"); setTimeout(()=>el.classList.remove("flash"),1400)}
async function show(name,keep,to){
  const top=keep?$("#main").scrollTop:0;
  const mv0=keep&&$("#mainvid");                  // keep the player where it was: a note must not lose your place
  const was=mv0&&mv0.readyState>=1?{t:mv0.currentTime,playing:!mv0.paused}:null;
  if(!keep) wasActive=false;
  S.current=name; if(!keep) loadList();
  const r=await fetch("/api/video/"+encodeURIComponent(name));
  if(!r.ok){if(S.current!==name) return; $("#main").innerHTML=`<div class="empty">No video called ${esc(name)}.</div>`;return}
  const v=await r.json(); if(S.current!==name) return;            // moved on while loading
  V=v; S.gallery=v.sheets;
  const t=v.timing, rv=v.review, notes=rv.notes||[], open=notes.filter(n=>n.status==="open"), done=notes.filter(n=>n.status!=="open");
  const B=v.beats||{}, probs=B.beats?B.beats.reduce((a,b)=>a+b.check.filter(x=>x.kind==="problem").length,0):0;
  const [vt,hook]=splitTitle(v.title), sc=v.scorecard;
  const scCol=sc?.hook==="fail"?"var(--bad)":!sc||sc.total==null?"var(--dim)":sc.total>=19?"var(--ok)":sc.total>=sc.write_at?"var(--accent)":"var(--bad)";
  if(!keep) beatF="all";
  playingBeat=null;
  const pane={beats:"",notes:"",script:"",pictures:"",upload:"",planning:"",logs:""};
  const byBeat={}; notes.forEach(n=>{if(n.beat!=null)(byBeat[n.beat]=byBeat[n.beat]||[]).push(n)});
  const openAt=i=>(byBeat[i]||[]).some(n=>n.status==="open"), badAt=b=>b.check.some(x=>x.kind==="problem");
  // ---- Notes & approvals
  pane.notes+=`<section id="s-review"><div class="sh"><h3 aria-level="2">Your review</h3>${open.length?`<span class="tag nn">${open.length} open note${open.length>1?"s":""}</span>`:""}</div>
    <p class="note">Approve each stop when you're happy, and leave notes on the whole video, on a beat (Beats tab), or on the exact
    moment you paused at (<b>Note at this moment</b> under the player, or <kbd>T</kbd>). They're saved to
    <code>review.md</code> in the video folder, and the assistant reads them at each step and replies here when fixed.</p>
    <div class="appr">${stopsOf(v).filter(s=>!s.with).map(s=>{const k=s.stage,l=s.label;
      return s.approved
      ?`<button class="ok" data-appr="unapprove" data-stage="${k}" title="Approved. Click to undo">${ic("check",14)} ${esc(l)} <small>${esc(s.approved)}</small></button>`
      :s.skipped?`<button class="ghost chk4u" data-appr="unskip" data-stage="${k}" title="${esc(skipWords(s))}. Click to be asked after all">${ic("check",14)} ${esc(l)}: checked for you${s.skipped.score!=null?` <small>${esc(s.skipped.score)}</small>`:""}</button>`
      :`<button class="ghost" data-appr="approve" data-stage="${k}">Approve ${esc(l)}</button>`}).join("")}</div>
    <p class="note" style="margin-top:6px">Made at the <b>${esc(v.level||"advanced")}</b> level: ${esc(v.level_words||"")}${stopsOf(v).some(s=>s.skipped)?` Checked for you: ${stopsOf(v).filter(s=>s.skipped).map(s=>`${esc(s.label.toLowerCase())} (${esc(skipWords(s))})`).join("; ")}.`:""}</p>
    <div class="subh">Notes</div>
    <div class="notes">${open.map(n=>noteHtml(n,true)).join("")||`<p class="note">No open notes.</p>`}</div>
    ${done.length?`<details><summary>${done.length} done</summary><div class="notes">${done.map(n=>noteHtml(n,true)).join("")}</div></details>`:""}
    <div class="addnote"><textarea id="gnote" rows="2" placeholder="A note on the whole video..."></textarea>
      <select id="gstage"><option value="">(any stage)</option>${v.review_stages.map(([k,l])=>`<option value="${k}">${esc(l)}</option>`).join("")}</select>
      <button id="gadd">Add note</button></div></section>`;
  // ---- Beats (or the staging check), and the before/after
  if(B.beats){
    const c=B.check, nBad=B.beats.filter(badAt).length, nNote=B.beats.filter(b=>openAt(b.i)).length;
    pane.beats+=`<section id="s-beats"><div class="sh"><h3 aria-level="2">Beats <span class="n">${B.beats.length}</span></h3><span class="grow"></span>
        <span class="chk ${c?(probs||c.total?"bad":"good"):""}">${c?((c.total??probs)?`${ic("alert",14)} last check: ${c.total??probs} problem${(c.total??probs)>1?"s":""}`
          :`${ic("check",14)} last check: no problems`):"check hasn't been run from here yet"}${c&&c.stale?` <b class="stale">&middot; plan.json changed since</b>`:""}</span>
        <button id="checkbtn" class="sm ghost">Run check</button>
        ${v.can_preview?`<button id="pvwbtn" class="sm" data-rbtn>${ic("play",13)} Make a new preview</button>`:""}</div>
      ${v.can_preview&&(v.redo.ok||v.redo.reason)?`<p class="note">${v.redo.ok?`Or redo one beat with its <b>redo</b> button (${v.redo.quality} quality, about
        ${v.redo.quality==="final"?"3-6 min":"1-2 min"} including re-joining the video${v.redo.quality==="final"?"; this video's frames are final size":""}).`
        :`Redo one beat: ${esc(v.redo.reason)}.`}</p>`:""}
      ${buildHtml(v)}
      <details class="chkout"><summary>Check output</summary><pre id="checkout">(run check)</pre></details>
      <div class="bfilt">${[["all","All",B.beats.length],["bad","Problems",nBad],["note","With notes",nNote]].map(([k,l,n])=>
        `<button class="${beatF===k?"on":""}" data-bf="${k}">${l} ${n}</button>`).join("")}</div>
      <div class="beats">${B.beats.map(b=>{
        const bn=(byBeat[b.i]||[]), bad=badAt(b), fps=B.fps||24, t=(Math.round(b.t0*fps)+0.5)/fps;
        return `<div class="beat ${bad?"bad":""} ${openAt(b.i)?"hasnote":""}" id="beat-${b.i}" data-bi="${b.i}" data-t="${t}" data-f="${bad?"bad":""} ${openAt(b.i)?"note":""}">
          <div class="bthumb">${b.frames.length?`<img loading="lazy" src="${b.frames[0]}" data-beatimg="${b.i}" data-k="0" alt="beat ${b.i}" title="Look through this beat's frames"
              role="button" tabindex="0" aria-label="Beat ${b.i}: look through its frames">`
            :b.sheets.length?`<a href="#" class="ph" data-beatimg="${b.i}" data-k="0">frames</a>`:`<span class="ph">not drawn</span>`}</div>
          <button type="button" class="bn" data-gobeat="${b.i}" title="Pick this beat and jump the video to it" aria-label="Beat ${b.i}: pick it and jump the video to ${fmt(b.t0)}">${b.i}</button>
          <div class="bt"><div class="bmeta"><span>${fmt(b.t0)} &ndash; ${fmt(b.t1)}</span><span class="tag">${esc(b.set)}</span>
              <span class="acts">${v.video?`<button class="sm ghost" data-play="${t}" title="Play from here (Enter)">${ic("play",12)} play</button>`:""}
              ${v.redo.ok?`<button class="sm ghost" data-redo="${b.i}" data-rbtn title="Render this beat again (${v.redo.quality} quality), then re-join the video (R)">${ic("redo",12)} redo</button>`:""}
              <button class="sm ghost" data-stagebeat="${b.i}" title="Drag this beat's staging from above">${ic("box",12)} stage</button>
              <a href="#" class="addb" data-beat="${b.i}" title="Write a note on this beat (N)">${ic("plus",13)} note</a></span></div>
            <div class="line">${esc(b.text)||"<i>(no text)</i>"}</div>
            ${b.check.map(x=>`<div class="ck ${x.kind}">${x.kind==="problem"?ic("alert",13)+" ":x.kind==="waiver"?"waiver: ":"note: "}${esc(x.text)}</div>`).join("")}
            ${bn.map(n=>noteHtml(n,false)).join("")}
            <div class="addnote" id="bn-${b.i}" style="display:none"><textarea rows="2" placeholder="What should change in beat ${b.i}?"></textarea>
              <button class="sm" data-save="${b.i}">Save</button></div>
            <div class="stagebox" id="sg-${b.i}" hidden></div></div></div>`}).join("")}</div></section>`;
  } else {
    if(B.error) pane.beats+=`<section id="s-beats"><h3 aria-level="2">Beats</h3><p class="note">Beats aren't available yet (${esc(B.error)}). They appear once there's a plan and a voice.</p></section>`;
    pane.beats+=`<section id="s-plan"><h3 aria-level="2">Staging check</h3><p class="note">Runs <code>python make_video.py check ${esc(v.name)}</code>. It must report 0 problems.</p>
      <button id="checkbtn">Run check</button><pre id="checkout" style="margin-top:10px;display:none"></pre></section>`;
  }
  pane.beats+=compareHtml(v);
  pane.beats+=toolsHtml(v);
  pane.beats+=looksHtml(v);
  pane.beats+=vsettingsHtml(v);
  // ---- Script & voice, Pictures, Upload, Planning, Logs
  if(v.script) pane.script+=`<section id="s-script"><div class="sh"><h3 aria-level="2">Script</h3>${t&&!t.error?`<span class="note" style="margin:0">${t.words} words &middot; ${t.seconds} s &middot; ${t.wpm} words/min</span>`:""}</div>
    <div class="script">${esc(v.script)}</div>${scriptEditHtml(v)}</section>`;
  else if(v.folders&&v.folders.some(f=>f.replace(/\\/g,"/").startsWith("bounce/clips/"))) pane.script+=`<section id="s-script"><h3 aria-level="2">Script</h3>
    <p class="note">No <code>script.txt</code> yet.</p>${scriptEditHtml(v)}</section>`;
  pane.script+=scriptCheckHtml(v);
  const gw=(t&&t.guessed)||[], capt=captionsHtml(v);   // #28: drag caption words into place on the voice
  // the voice's words as a transcript (#25): the beats' lines with their times (else the script), behind a Script
  // toggle next to the clips, and the clips point at it
  const words=B.beats&&B.beats.some(b=>b.text)?`<ol class="vtrans">${B.beats.map(b=>`<li><span class="t">${fmt(b.t0)}</span> ${esc(b.text)||"<i>(no words)</i>"}</li>`).join("")}</ol>`
    :v.script?`<div class="script">${esc(v.script)}</div>`:"";
  if(v.audio.length) pane.script+=`<section id="s-voice"><h3 aria-level="2">Voice</h3><p class="note">The assistant can't hear audio, so you're the only one who can check these.</p>
    <div class="audio">${v.audio.map((a,i)=>`<label>${esc(a.label)}</label><audio controls preload="none" src="${a.url}" aria-label="${esc(a.label)}"${words?` aria-describedby="vtrnote"`:""}></audio>`).join("")}</div>
    ${words?`<p class="note vtrline" id="vtrnote"><button type="button" class="sm ghost" id="vtrbtn" aria-expanded="false" aria-controls="vtrwrap">${ic("doc",13)} Script</button>
      <span>The words the voice reads, beat by beat, with their times: a transcript of these clips.</span></p>
      <div id="vtrwrap" hidden>${words}</div>`:""}
    ${gw.length?`<div class="guessed"><div class="subh">Caption words placed by guess <span class="n">${gw.length}</span></div>
      <p class="note">The voice aligner couldn't find these, so they were laid over the speech around them. Single words
      sit between their neighbours and are usually right; check the runs (marked) by playing from there.</p>
      <p>${gw.map(g=>`<button class="ghost sm${g.run>=3?" run":""}" data-gseek="${g.at??""}" data-gi="${g.i}" title="${capt?"Open it in Fix caption timing":g.at!=null?`Play from ${g.at.toFixed(1)} s`:""}${g.run>=3?` · part of ${g.run} in a row`:""}">${esc(g.word)}${g.at!=null?` <small>${g.at.toFixed(1)}s</small>`:""}</button>`).join(" ")}</p></div>`:""}
    ${musicLine(v)}${capt}${voiceRedoHtml(v)}</section>`;
  else if(v.build&&v.build.voice) pane.script+=`<section id="s-voice"><h3 aria-level="2">Voice</h3>${voiceRedoHtml(v)}</section>`;
  pane.script+=dubHtml(v);
  pane.script+=scoreHtml(v);
  if(v.cast_sheet) pane.pictures+=`<section id="s-cast"><h3 aria-level="2">Cast sheet</h3><img class="big" data-single="${v.cast_sheet}" src="${v.cast_sheet}" alt="cast sheet" role="button" tabindex="0" aria-label="Cast sheet: see it big"></section>`;
  if(v.sets_sheet) pane.pictures+=`<section id="s-sets"><h3 aria-level="2">Sets &amp; props</h3><p class="note">The places, creatures and props built for this video
    (front / wide / back views of each set; a grey stand-in shows the scale). Click to enlarge.</p>
    <img class="big" data-single="${v.sets_sheet}" src="${v.sets_sheet}" alt="sets sheet" role="button" tabindex="0" aria-label="Sets and props sheet: see it big"></section>`;
  pane.pictures+=pacingHtml(v);                     // one page that sums up the timing, so above the storyboard
  if(v.sheets.length) pane.pictures+=`<section id="s-board"><div class="sh"><h3 aria-level="2">Storyboard <span class="n">${v.sheets.length} sheets</span></h3></div>
    <div class="sheets">${v.sheets.map((s,i)=>`<img loading="lazy" data-i="${i}" src="${s}" alt="storyboard sheet ${i+1}" role="button" tabindex="0" aria-label="Storyboard sheet ${i+1}: see it big">`).join("")}</div></section>`;
  pane.upload+=uploadHtml(v);
  if(v.preprod.length||v.plan_doc) pane.planning+=`<section id="s-preprod"><h3 aria-level="2">Pre-production</h3>
    ${v.plan_doc?`<details ${v.preprod.length?"":"open"}><summary>Planning doc <code>${esc(v.plan_doc.path)}</code></summary><div class="md">${md(v.plan_doc.text)}</div></details>`:""}
    ${v.preprod.map(d=>`<details><summary>${esc(d.name)}</summary><div class="md">${md(d.text)}</div></details>`).join("")}</section>`;
  if(v.logs.length) pane.logs+=`<section id="s-logs"><h3 aria-level="2">Render logs (last lines)</h3>
    ${v.logs.map(l=>`<details><summary>${esc(l.name)}</summary><pre>${esc(l.text)}</pre></details>`).join("")}</section>`;
  const badge={beats:probs, notes:open.length};
  const k=S.shown.findIndex(x=>x.name===name);
  // ---- what's next: the first stop ready for your OK, else notes with the assistant, else upload, else the next stage
  const sdone=Object.fromEntries(v.stages.map(s=>[s.key,s.done])), appr=rv.approved||{};
  // an uploaded video isn't asked for approvals any more (the same rule as the Home page)
  const waiting=v.uploaded?[]:stopsOf(v).filter(s=>s.waiting).map(s=>[s.stage,s.label]), todo=v.stages.find(s=>!s.done);
  const nowKey=waiting.length?R2S[waiting[0][0]]:todo?todo.key:null;
  const nextCard=(i,tt,sub,acts,calm)=>`<div class="nextc ${calm?"calm":""}" id="nextc"><div class="bell">${ic(i,20)}</div>
    <div class="txt"><b>${tt}</b><small>${sub}</small></div>${acts?`<div class="acts">${acts}</div>`:""}</div>`;
  let nx="";
  if(waiting.length){
    const [wk,wl]=waiting[0], more=waiting.slice(1).map(w=>esc(w[1].toLowerCase()));
    const bits=[open.length?`${open.length} open note${open.length>1?"s":""}`:"",probs?`${probs} check problem${probs>1?"s":""}`:""].filter(Boolean);
    nx=nextCard("bell",`Your turn: look at the ${esc(wl.toLowerCase())}`,
      (bits.length?`${bits.join(" and ")} still to sort out, or approve it as it is.`:"Approve it when you're happy, or leave a note for the assistant.")
        +(more.length?` Also ready for your OK: ${more.join(", ")}.`:""),
      `<button class="ghost" data-go="${R2S[wk]}">${ic("image",15)} Show it</button>
       <button data-appr="approve" data-stage="${wk}">${ic("check",15)} Approve ${esc(wl.toLowerCase())}</button>
       <button class="ghost" id="nxnote">${ic("pencil",15)} Leave a note</button>`);
  } else if(open.length) nx=nextCard("pencil",`${open.length} note${open.length>1?"s are":" is"} with the assistant`,
      "It replies here when each one is fixed.",`<button class="ghost" data-totab="notes">See the notes</button>`,true);
  else if(sdone.final&&v.video&&!v.uploaded) nx=nextCard("upload","The final video is ready to upload",
      "The title, description and thumbnail are on the Upload tab.",`<button data-totab="upload">${ic("upload",15)} Upload details</button>`);
  else if(todo&&!v.uploaded) nx=nextCard("arrow",`Next: ${esc(todo.label.toLowerCase())}`,"Ask the assistant to carry on from here.","",true);
  const simple=simpleView(), lv=userLevel(), fold=FOLDED[lv]||[];
  if(simple&&!nx) nx=nextCard(v.uploaded?"check":"arrow",v.uploaded?"This video is out: nice work":"Nothing is waiting for you",
    v.uploaded?"Its channel numbers go on the Channel page.":"Ask the assistant to carry on, or start a new video.","",true);
  const nDone=v.stages.filter(s=>s.done).length, lastDone=[...v.stages].reverse().find(s=>s.done);
  const where=simple?`<p class="vwhere">${v.uploaded?"Made and uploaded.":nDone===v.stages.length?"Every step is done.":nDone?`${nDone} of ${v.stages.length} steps done. The last one: <b>${esc(lastDone.label.toLowerCase())}</b>.`:"Just started: no steps done yet."}</p>`:"";
  const fullBtn=lv!=="beginner"?"":simple
    ?`<p class="vfullp"><button class="ghost" id="vfull">${ic("list",15)} Show everything</button> <span class="note">the beats, notes, pictures, upload details and more</span></p>`
    :`<p class="vfullp"><button class="ghost sm" id="vsimple">Simple view</button></p>`;
  const steps=v.stages.map(s=>`<li class="${s.done?"done":""} ${s.key===nowKey?"now":""}"><a href="#" data-go="${s.key}"
      title="${esc(s.label)}: ${s.done?"done":"not yet"}">${s.done?ic("check",13):""}<span>${esc(s.label)}</span></a></li>`).join("");
  const mus=(v.music_sections||[]).filter((m,k)=>k&&m.t!=null), endT=B.beats&&B.beats.length?B.beats[B.beats.length-1].t1:0;
  // the strip is one Tab stop (a toolbar): the arrow keys move along the beats, Enter or Space jumps to one
  const strip=v.video&&B.beats?`<div class="bstripw"><div class="bstrip" role="toolbar" aria-label="Beats along the video (arrow keys move, Enter jumps)">${B.beats.map((b,n)=>`<i data-sb="${b.i}" style="flex-grow:${Math.max(.3,b.t1-b.t0).toFixed(2)}"
        class="${badAt(b)?"bad":openAt(b.i)?"note":""}" title="beat ${b.i} &middot; ${fmt(b.t0)}" role="button" tabindex="${n?-1:0}"
        aria-label="Beat ${b.i} at ${fmt(b.t0)}${badAt(b)?", has a problem":openAt(b.i)?", has an open note":""}"></i>`).join("")}
        ${endT?mus.map(m=>`<b class="mchg" style="left:${(100*m.t/endT).toFixed(2)}%" title="music: ${esc(musicName(m.label))} from ${fmt(m.t)}"></b>`).join(""):""}</div>
      <div class="blegend"><span><i style="background:var(--bad)"></i>problem</span><span><i style="background:var(--warn)"></i>open note</span>
        <span class="grow"></span><span id="bwhere"></span></div></div>`:"";
  const tabs=VTABS.filter(([k])=>pane[k]), nFold=tabs.filter(([k])=>fold.includes(k)).length;
  const h=`<div class="page vpage${simple?" simple":""}">
    <div class="crumbs"><a href="#@videos">${ic("film",14)} Videos</a><span>/</span><span>${esc(v.name)}</span><span class="grow"></span>
      ${manageButtons()}
      <button class="ghost sm" id="vidprev" title="Previous video (K)" ${k<=0?"disabled":""}>${ic("chevl",15)}</button>
      <button class="ghost sm" id="vidnext" title="Next video (J)" ${k<0||k>=S.shown.length-1?"disabled":""}>${ic("chevr",15)}</button></div>
    <section class="vadmin" id="vadmin" hidden aria-live="polite"></section>
    <div class="vhead"><div><h1>${esc(vt||v.name)}</h1>${hook?`<p class="hook">${esc(hook)}</p>`:v.title?"":`<p class="hook">Not in the ledger yet.</p>`}</div>
      <div class="chips">${v.uploaded?`<span class="tag okt" title="${esc(v.status)}">${ic("check",12)} uploaded</span>`:v.status?`<span class="tag">${esc(v.status)}</span>`:""}
        ${v.date?`<span class="tag">${esc(v.date)}</span>`:""}
        ${t&&!t.error?`<span class="tag">${t.seconds} s</span><span class="tag">${t.words} words &middot; ${t.wpm}/min</span>`:""}
        ${sc&&sc.total!=null?`<span class="tag" style="color:${scCol}">score ${sc.total}/${sc.max}${sc.hook==="fail"?" · hook needs revision":""}</span>`:""}
        ${v.folders.map(f=>`<code class="folder">${esc(f)}</code>`).join("")}</div></div>
    <ol class="track">${steps}</ol>
    ${where}
    <div id="prog"></div>
    ${nx}
    ${fullBtn}
    <div class="vgrid">
    <aside class="vside"><div class="stick">${v.video?`<div class="player" id="vplayer"><video id="mainvid" controls preload="metadata" src="${v.video.url}" aria-describedby="vidtr">${vtt(v)}</video>
        <span class="vh" id="vidtr">${B.beats?"Its words, with their times, are in the Beats tab"+(v.audio.length?" and under Script on the Script and voice tab":"")+".":""}${v.upload&&v.upload.srt?" Captions can be turned on in the player.":""}</span>
        ${strip}
        <div class="pmeta"><span class="tag">${esc(v.video.kind)}</span><span class="tag">${v.video.mb} MB</span>
          ${v.video_prev?`<a href="#" id="tocompare">Compare with the previous ${ic("arrow",13)}</a>`:""}</div>
        ${verifyHtml(v)}
        <div class="atnote"><button class="sm ghost" id="atbtn" title="Pause and write a note about this exact moment (T)">${ic("plus",13)} Note at this moment</button>
          <div class="addnote" id="atbox" style="display:none"><div class="atwhere" id="atwhere"></div>
            <textarea id="attext" rows="2" placeholder="What should change here?"></textarea>
            <button class="sm" id="atsave">Save</button></div></div></div>`
      :`<div class="player none" id="vplayer"><div class="noclip">${ic("film",30)}<b>No video yet</b>
        <span>${v.can_preview?"Make a preview from the Beats tab, or ask the assistant.":"It shows here after the first preview render."}</span></div></div>`}
    </div></aside>
    <div class="vmain">
      <nav class="vtabs">${tabs.map(([k,l,i])=>`<a href="#" data-tab="${k}"${fold.includes(k)?` class="folded"`:""}>${ic(i,15)} ${l}${badge[k]?` <span class="cnt">${badge[k]}</span>`:""}</a>`).join("")}${nFold?`<a href="#" class="vmore" title="${esc(tabs.filter(([k])=>fold.includes(k)).map(([,l])=>l).join(", "))}">More ${ic("chevr",13)}</a>`:""}</nav>
      ${tabs.map(([k])=>`<div class="pane" data-pane="${k}">${pane[k]}</div>`).join("")}
    </div></div></div>`;
  $("#main").innerHTML=h; setTab(vtab,false); $("#main").scrollTop=top;
  if(was){const mv=$("#mainvid"); if(mv){const back=()=>{mv.currentTime=was.t; if(was.playing) mv.play().catch(()=>{})};
    if(mv.readyState>=1) back(); else mv.addEventListener("loadedmetadata",back,{once:true});}}
  if(!keep) S.curBeat=null; else if(S.curBeat!=null){const el=document.querySelectorAll(".beat")[S.curBeat]; if(el){el.classList.add("cur");
    const sb=document.querySelector(`.bstrip [data-sb="${el.dataset.bi}"]`); if(sb) sb.classList.add("cur")}}
  pollProgress(name);
  wireUpload(v,name);
  wireScore(v,name);
  // ---- wiring
  document.querySelectorAll(".vtabs [data-tab]").forEach(a=>a.onclick=e=>{e.preventDefault(); setTab(a.dataset.tab)});
  const vm=$(".vtabs .vmore"); if(vm) vm.onclick=e=>{e.preventDefault(); unfold()};
  if($("#vfull")) $("#vfull").onclick=()=>{store.set("vfull",1); show(name,true)};
  if($("#vsimple")) $("#vsimple").onclick=()=>{store.set("vfull",null); show(name,true)};
  const hk=$(".vhead .hook");                       // a long ledger hook shows 2 lines; click for the rest
  if(hk&&hk.scrollHeight>hk.clientHeight+8){hk.classList.add("more"); hk.title="Click to show all";   // a button for the keyboard too
    hk.setAttribute("role","button"); hk.tabIndex=0; hk.setAttribute("aria-expanded","false");
    hk.onclick=()=>hk.setAttribute("aria-expanded",String(hk.classList.toggle("open")))}
  $("#vidprev").onclick=()=>stepVideo(-1); $("#vidnext").onclick=()=>stepVideo(1);
  wireManage(v);
  if($("#tocompare")) $("#tocompare").onclick=e=>{e.preventDefault(); const d=$("#s-compare"); if(d){d.open=true; flash(d.closest("section"))}};
  document.querySelectorAll(".sheets img").forEach(img=>img.onclick=()=>{S.gallery=v.sheets;S.caps=[];openLb(+img.dataset.i)});
  document.querySelectorAll("img[data-single]").forEach(img=>img.onclick=()=>{S.gallery=[img.dataset.single];openLb(0)});
  if($("#pacebtn")) $("#pacebtn").onclick=()=>runPacing(name);
  if($("#fcbtn")) $("#fcbtn").onclick=()=>runFewerCuts(name,false);
  wireLooks(name,v);
  document.querySelectorAll("[data-tool]").forEach(b=>b.onclick=()=>runTool(name,b.dataset.tool));
  document.querySelectorAll("[data-go]").forEach(a=>a.onclick=e=>{e.preventDefault();
    const [tab,id]=STAGE_GO[a.dataset.go]||[], el=document.getElementById(B.beats||a.dataset.go!=="plan"?id:"s-plan");
    if(tab&&!el&&document.querySelector(`.vtabs [data-tab="${tab}"]`)) return setTab(tab);
    flash(el)});
  document.querySelectorAll("[data-appr]").forEach(b=>b.onclick=()=>post(name,{action:b.dataset.appr,stage:b.dataset.stage}));
  document.querySelectorAll("[data-act]").forEach(b=>b.onclick=()=>{
    if(b.dataset.act==="delete"&&!confirm("Delete note #"+b.dataset.id+"?")) return;
    post(name,{action:b.dataset.act,id:+b.dataset.id})});
  $("#gadd").onclick=()=>{const tx=$("#gnote").value.trim(); if(tx) post(name,{action:"add",text:tx,stage:$("#gstage").value||null})};
  document.querySelectorAll("a[data-beat]:not(.addb)").forEach(a=>a.onclick=e=>{e.preventDefault(); flash(document.getElementById("beat-"+a.dataset.beat),"center")});
  document.querySelectorAll("a.addb").forEach(a=>a.onclick=e=>{e.preventDefault();const box=$("#bn-"+a.dataset.beat);
    box.style.display=box.style.display==="none"?"flex":"none"; box.querySelector("textarea").focus()});
  document.querySelectorAll("[data-save]").forEach(b=>b.onclick=()=>{const tx=$("#bn-"+b.dataset.save+" textarea").value.trim();
    if(tx) post(name,{action:"add",text:tx,beat:+b.dataset.save})});
  document.querySelectorAll("a[data-pt]").forEach(a=>a.onclick=e=>{e.preventDefault();
    if(v.video) playAt(v.video.url,+a.dataset.pt)});
  document.querySelectorAll("[data-stagebeat]").forEach(b=>b.onclick=()=>{const i=b.dataset.stagebeat, box=$("#sg-"+i);
    box.hidden=!box.hidden; b.classList.toggle("on",!box.hidden);
    if(!box.hidden) stageOpen(box,name,+i); else box.innerHTML=""});
  wireAtNote(name,B);
  const mv=$("#mainvid");
  const goBeat=i=>{const el=document.getElementById("beat-"+i); if(!el) return;
    if(el.style.display==="none"){beatF="all"; applyBeatF()}
    selectBeat([...document.querySelectorAll(".beat")].indexOf(el),true);
    if(mv) mv.currentTime=+el.dataset.t};
  document.querySelectorAll("[data-sb]").forEach(s=>s.onclick=()=>goBeat(+s.dataset.sb));
  const bs=$(".bstrip"); if(bs) bs.onkeydown=e=>{             // the strip's arrow keys: one beat along (Home / End: the ends)
    const all=[...bs.querySelectorAll("[data-sb]")], i=all.indexOf(e.target); if(i<0) return;
    const to={ArrowRight:i+1,ArrowDown:i+1,ArrowLeft:i-1,ArrowUp:i-1,Home:0,End:all.length-1}[e.key]; if(to==null) return;
    e.preventDefault(); const n=all[Math.max(0,Math.min(all.length-1,to))];
    all.forEach(x=>x.tabIndex=x===n?0:-1); n.focus()};
  document.querySelectorAll("[data-gobeat]").forEach(b=>b.onclick=()=>goBeat(+b.dataset.gobeat));
  document.querySelectorAll("[data-gseek]").forEach(b=>b.onclick=()=>{   // a guessed caption word: play from just before it
    if($("#s-capt")) return;                         // (or, with the caption editor there, open it at that word)
    const at=parseFloat(b.dataset.gseek); if(isNaN(at)) return;
    const p=mv||document.querySelector("#s-voice audio"); if(!p) return;
    p.currentTime=Math.max(0,at-1.0); p.play().catch(()=>{})});
  document.querySelectorAll(".beat").forEach(el=>el.addEventListener("click",e=>{
    if(e.target.closest("a,button,textarea,input,select,img,.stagebox,.addnote,.nt,.ck")) return;
    goBeat(+el.dataset.bi)}));
  document.querySelectorAll("[data-bf]").forEach(b=>b.onclick=()=>{beatF=b.dataset.bf; applyBeatF()});
  applyBeatF();
  if(mv&&B.beats){mv.addEventListener("timeupdate",()=>markPlaying(B,mv.currentTime)); markPlaying(B,mv.currentTime)}
  if($("#nxnote")) $("#nxnote").onclick=()=>{setTab("notes"); const g=$("#gnote"); if(g){g.scrollIntoView({behavior:smooth(),block:"center"}); g.focus()}};
  document.querySelectorAll("[data-totab]").forEach(b=>b.onclick=()=>{setTab(b.dataset.totab);
    const p=document.querySelector(`.pane[data-pane="${b.dataset.totab}"]`); if(p) flash(p.firstElementChild)});
  document.querySelectorAll("[data-beatimg]").forEach(el=>el.onclick=e=>{e.preventDefault();
    const b=B.beats[+el.dataset.beatimg]; S.gallery=[...b.frames,...b.sheets];
    S.caps=[...b.frames.map((_,k)=>`beat ${b.i} - key frame ${k+1} of ${b.frames.length}`),...b.sheets.map((_,k)=>`beat ${b.i} - every frame, sheet ${k+1}`)];
    openLb(+el.dataset.k)});
  document.querySelectorAll("[data-play]").forEach(b=>b.onclick=()=>playAt(v.video.url,+b.dataset.play));
  const trb=$("#vtrbtn"); if(trb) trb.onclick=()=>{const w=$("#vtrwrap"), on=w.hidden; w.hidden=!on; trb.setAttribute("aria-expanded",String(on))};
  $("#checkbtn").onclick=()=>runCheck(name,true);
  if($("#pvwbtn")) $("#pvwbtn").onclick=()=>startRender(name,{kind:"preview"},
    `Make a new preview of the whole video "${name}"?\n\nIt takes a few minutes (longer for long videos). The current video is kept, so you can compare the two.`
    +checkWarn(B));
  wireBuild(v,name,B);
  wireCaptions(v,name,()=>show(name,true));
  wireVsettings(v,async r=>{                       // saved or undone: reload, keep the box open, say what's next
    await show(name,true); if(S.current!==name) return;
    const box=$("#s-vset"), d=box&&box.querySelector("details"), m=$("#vsmsg"); if(!box||!m) return;
    if(d) d.open=true; flash(box);
    const kept=v.vsettings&&v.vsettings.frames, NAMES={captions:"captions",caption_color:"caption colour",watermark:"watermark",
      music:"music",music_db:"music level",loudness:"loudness",highlights:"highlights",outfit:"outfits"};
    if(r.undone){m.textContent="Undone: plan.json is back as it was before the last save."; return}
    const what=(r.changed||[]).map(k=>NAMES[k]||k).join(", ");
    if(r.next==="post"&&kept&&$('[data-build="post"]')){
      m.innerHTML=`Saved ${esc(what)}. To see it in the video: <button class="sm ghost" id="vspost">${ic("music",13)} Captions &amp; mix again</button>`;
      $("#vspost").onclick=()=>$('[data-build="post"]').click();
    }else m.textContent=`Saved ${what}. ${r.next==="preview"?"Outfits are drawn into the pictures: make a new preview to see them.":"Make a preview to see it in the video."}`;
  });
  wireScriptEdit(v,async r=>{
    await show(name,true); if(S.current!==name) return;
    const s=$("#s-scriptcheck")||$("#s-script"); if(s) flash(s);
    const box=$("#s-script");
    if(box&&(r.voice||r.plan)) box.insertAdjacentHTML("beforeend",`<p class="note" style="color:var(--warn)">${ic("alert",13)} Saved.
      ${r.voice?"The voice still says the old words: make it again (Make the voice again &gt; Start over) when the script is done. ":""}${r.plan?"The beats in plan.json still have the old lines: changed lines need staging again.":""}</p>`);
  });
  document.querySelectorAll("[data-redo]").forEach(b=>b.onclick=()=>{const i=+b.dataset.redo;
    startRender(name,{kind:"beat",beat:i},`Redo beat ${i} at ${v.redo.quality} quality (about ${v.redo.quality==="final"?"3-6 minutes":"1-2 minutes"}, most of it re-joining the video), then re-join the video?\n\nThe current video is kept, so you can compare the two.`+checkWarn(B))});
  runCheck(name,false);          // a check already running (started earlier or in another tab): follow it
  if(to){                        // a Studio "waiting on you" item: jump to the exact spot
    let tab=null, el=null;
    if(to==="check"){tab="beats"; el=document.getElementById(B.beats?"s-beats":"s-plan");}
    else if(to==="upload"){tab="upload"; el=document.getElementById("s-upload");}
    else if(to==="render"||to==="stalled") el=document.getElementById("prog");
    else if(to==="approve"){el=document.getElementById("nextc");          // the card, with the tab that shows what to look at
      const g=waiting.length&&STAGE_GO[R2S[waiting[0][0]]]; tab=g&&g[0]&&document.querySelector(`.vtabs [data-tab="${g[0]}"]`)?g[0]:null;
      if(!el){tab="notes"; el=document.querySelector("#s-review .appr")}}
    else if(to==="notes"){tab="notes"; el=document.querySelector("#s-review .notes")||document.getElementById("s-review");}
    else if(to==="timing"){tab="script"; el=document.querySelector("#s-voice .guessed")||document.getElementById("s-voice");}
    else if(/^looks/.test(to)){tab="beats";                // the Studio's Screening room (#92): looks:<id> = that comparison
      const id=to.slice(6), box=document.querySelector("#s-looks details"); if(box) box.open=true;
      el=(id&&[...document.querySelectorAll(".lkres")].find(x=>x.dataset.lkid===id))||document.getElementById("s-looks");}
    else {tab="notes"; el=document.getElementById("s-review");}
    if(tab) setTab(tab,false);
    if(el) requestAnimationFrame(()=>flash(el,"start"));
  }
}
// ---- the Beats tab's filter (all / problems / with notes) and the beat the player is on
function applyBeatF(){
  document.querySelectorAll("[data-bf]").forEach(b=>b.classList.toggle("on",b.dataset.bf===beatF));
  document.querySelectorAll(".beat").forEach(el=>el.style.display=beatF==="all"||el.dataset.f.split(" ").includes(beatF)?"":"none");
}
function markPlaying(B,t){
  const i=beatAt(B,t); if(i===playingBeat) return; playingBeat=i;
  document.querySelectorAll(".bstrip i").forEach(s=>s.classList.toggle("now",+s.dataset.sb===i));
  document.querySelectorAll(".beat").forEach(e=>e.classList.toggle("playing",+e.dataset.bi===i));
  const w=$("#bwhere"); if(w&&i!=null) w.textContent="playing beat "+i;
}
// ---- check: runs in the background on the server; its output streams in here
let checkT=null;
async function runCheck(name,start){
  clearTimeout(checkT);
  let s;
  try{s=await (await fetch("/api/check/"+encodeURIComponent(name),start?{method:"POST",headers:{"X-Dashboard":"1"}}:{})).json()}
  catch(e){if(start){const o=$("#checkout"); if(o){o.style.display="block"; o.textContent="failed: "+e}} return}
  if(S.current!==name) return;
  const b=$("#checkbtn"), o=$("#checkout"); if(!b) return;
  if(!s.running){
    if(start||checkWas===name){checkWas=null; o.style.display="block"; o.textContent=s.output;
      if(V&&V.beats&&V.beats.beats) return show(name,true).then(()=>{const p=$("#checkout"); if(p){p.textContent=s.output; const d=p.closest("details"); if(d) d.open=true}});
      b.disabled=false; b.textContent="Run check again"}
    return;
  }
  checkWas=name;
  const nb=V&&V.beats&&V.beats.beats?V.beats.beats.length:null;
  b.disabled=true; b.textContent=`Checking... ${nb?`beat ${Math.min(s.beats,nb)} of ${nb}, `:""}${s.seconds}s`;
  o.style.display="block"; const d=o.closest("details"); if(d) d.open=true;
  const atEnd=o.scrollTop+o.clientHeight>=o.scrollHeight-20;
  o.textContent=s.output||"(starting...)"; if(atEnd) o.scrollTop=o.scrollHeight;
  checkT=setTimeout(()=>runCheck(name,false),1000);
}
let checkWas=null;
// ---- pacing report (tools/pacing.py): shot lengths, cut rate, the hook, sound and captions on one sheet
function pacingHtml(v){
  const p=v.pacing; if(!p||(!p.can&&!p.sheet)) return "";
  const st=p.stats||{}, fl=p.flags||[], ch=p.changed_after_render||[];
  const sum=p.made?`${st.count} shots &middot; ${st.per_s} a second &middot; median ${st.median} s${p.first_cut!=null?` &middot; first cut ${p.first_cut.toFixed(2)} s`:""}`:"";
  const warn=!p.made?"":ch.length?`Made from a plan that changed after the render (${esc(ch.join(", "))}): it describes the plan, not the video on disk.`
    :p.rendered===false?"Not rendered yet: it describes the plan."
    :p.old?"The plan, voice or video changed since this report was made: make it again.":"";
  return `<section id="s-pacing"><div class="sh"><h3 aria-level="2">Pacing ${sum?`<span class="n">${sum}</span>`:""}</h3></div>
    <p class="note">How the video is timed: every shot (a thumbnail each), where the cuts land on the words, the voice,
    captions and sound effects, and anything off the house style. Built from plan.json in a few seconds, no render.</p>
    ${warn?`<p class="note" style="color:var(--warn)">${warn}</p>`:""}
    ${p.made?(fl.length?`<ul class="pflags">${fl.map(f=>`<li>${esc(f)}</li>`).join("")}</ul>`
      :`<p class="note" style="color:var(--ok)">${ic("check",13)} No flags: in the house style.</p>`):""}
    ${p.sheet?`<img class="big" data-single="${p.sheet}" src="${p.sheet}" alt="pacing sheet: a timeline of the shots, cuts, voice, captions and sound">`:""}
    ${p.can?`<p><button class="sm ghost" id="pacebtn">${p.made?"Make it again":"Make the pacing report"}</button> <span id="paceout" role="status"></span></p>`:""}
    ${p.can?fewerCutsHtml(p):""}</section>`;
}
// ---- Fewer cuts (#79, bounce/tools/plan_fewercuts.py): merge neighbouring shots of the same subject (a punch moves
// onto the held shot), shortest first, each tried with check's camera rules; never the hook. A preview, then Apply.
function fewerCutsHtml(p){
  const fast=(p.flags||[]).some(f=>/shots a second|cuts a minute|shot every/i.test(f));
  return `<div class="fcuts${fast?" hot":""}" id="fcuts"><h4 aria-level="3">${ic("film",14)} Fewer cuts</h4>
    <p class="note">${fast?"It cuts faster than the house style. ":""}Merges a shot into the one before it when both show
      the same person at a similar size (its punch moves onto the held shot), shortest first, until a shot holds about
      1.4 s, checked with check's camera rules. Never in the first 3 s. Shows what it would do first.</p>
    <label class="trow" style="margin:0"><input type="checkbox" id="fctwo"> Two-shots too: a speaker and the one reacting may become one shot of both</label>
    <p class="trow"><button class="sm ghost" id="fcbtn">See what it would merge</button> <span id="fcout" class="note" role="status"></span></p>
    <div id="fcres"></div></div>`;
}
async function runFewerCuts(name,apply){
  const b=$("#fcbtn"), o=$("#fcout"), box=$("#fcres"), two=$("#fctwo").checked; if(!b) return;
  b.disabled=true; o.textContent=apply?"Applying...":"Trying each merge with check's rules (up to a minute)...";
  if(apply) box.querySelectorAll("button").forEach(x=>x.disabled=true);
  let r;
  try{r=await (await fetch("/api/fewercuts/"+encodeURIComponent(name),{method:"POST",
    headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify({apply,two_shots:two})})).json()}
  catch(e){b.disabled=false; o.textContent="failed: "+e; return}
  if(S.current!==name) return;
  b.disabled=false; o.textContent="";
  if(r.error&&!r.merges){box.innerHTML=`<pre>${esc(r.error)}</pre>`; return}
  if(r.applied){await show(name,true); const s=$("#s-pacing"); if(s) s.scrollIntoView({behavior:smooth()});
    flashOut(`Merged ${r.merges.length} shot${r.merges.length===1?"":"s"}: ${r.per_min_before} → ${r.per_min_after} cuts a minute. Check it, then make the pacing report and a preview.`); return}
  const head=`<b>${r.per_min_before} → ${r.per_min_after}</b> cuts a minute, a shot every ${r.avg_before} → ${r.avg_after} s (${r.shots_before} → ${r.shots_after} shots)`;
  box.innerHTML=!r.merges.length?`<p class="note">Nothing it can merge${two?"":": try Two-shots"}. ${r.refused.length?r.refused.length+" pair(s) failed check's rules.":""}</p>`
    :`<p>${head}${r.reached?"":` <span class="note">(the 1.4 s target needs merges the rules don't allow)</span>`}</p>
      <ul class="fclist">${r.merges.map(m=>`<li>${esc(m.text)}</li>`).join("")}</ul>
      ${r.refused.length?`<details><summary class="note">${r.refused.length} kept: check's rules said no</summary><ul class="fclist">${r.refused.map(x=>`<li>${esc(x)}</li>`).join("")}</ul></details>`:""}
      <p class="trow"><button class="sm" id="fcapply">${ic("check",13)} Apply: write plan.json</button><span class="note">The old plan is kept as plan.prev.json.</span></p>`;
  const ap=$("#fcapply"); if(ap) ap.onclick=()=>runFewerCuts(name,true);
}
function flashOut(text){const o=$("#fcout"); if(o) o.textContent=text}
async function runPacing(name){
  const b=$("#pacebtn"), o=$("#paceout"); if(!b) return;
  b.disabled=true; b.textContent="Measuring..."; o.textContent="";
  let r;
  try{r=await (await fetch("/api/pacing/"+encodeURIComponent(name),{method:"POST",headers:{"X-Dashboard":"1"}})).json()}
  catch(e){b.disabled=false; b.textContent="Try again"; o.textContent="failed: "+e; return}
  if(S.current!==name) return;
  if(r.error){b.disabled=false; b.textContent="Try again"; o.innerHTML=`<pre>${esc(r.error)}</pre>`; return}
  await show(name,true);
  const s=$("#s-pacing"); if(s) s.scrollIntoView({behavior:smooth()});
}
// ---- Script check (tools/scriptcheck.py) and Verify (tools/verify.py): about a second each; they report, never approve
const when=s=>new Date(s*1000).toLocaleString([], {month:"short",day:"numeric",hour:"2-digit",minute:"2-digit"});
function scriptCheckHtml(v){
  const c=v.scriptcheck; if(!c||!c.can) return "";
  const r=c.last, LV={FAIL:"bad",WARN:"warn",LOOK:"look",PASS:"ok"};
  const sum=r?`${r.fails} fail &middot; ${r.warns} warn${r.looks?` &middot; ${r.looks} to check by eye`:""}`:"";
  return `<section id="s-scriptcheck"><div class="sh"><h3 aria-level="2">Script check ${r?`<span class="n">${sum}</span>`:""}</h3></div>
    <p class="note">The script against the script skill's rules: PASS, WARN (a target you can break on purpose),
      FAIL (a hard rule) and LOOK (can't be told from the words: read it yourself). Runs
      <code>python make_video.py scriptcheck ${esc(v.name)}</code>; it doesn't approve anything.</p>
    ${r?`${r.stale?`<p class="note" style="color:var(--warn)">The script changed since this check: run it again.</p>`:""}
      <p class="note" style="margin:0 0 6px">${esc(r.head)} &middot; checked ${when(r.when)}</p>
      <ul class="tcheck">${r.lines.map(x=>`<li class="${LV[x.level]||""}"><b>${x.level}</b><span><i>${esc(x.what)}</i>: ${esc(x.detail)}</span></li>`).join("")}</ul>`:""}
    <p><button class="sm ghost" data-tool="scriptcheck">${r?"Check it again":"Check the script"}</button> <span id="tout-scriptcheck" role="status"></span></p></section>`;
}
function verifyHtml(v){
  const c=v.verify; if(!c||!c.can) return "";
  const r=c.last, bad=r&&(r.total??r.problems.length);
  const chip=!r?"":bad?`<span class="chk bad">${ic("alert",13)} ${bad} problem${bad>1?"s":""}</span>`
    :`<span class="chk good">${ic("check",13)} file OK${r.warnings.length?`, ${r.warnings.length} warning${r.warnings.length>1?"s":""}`:""}</span>`;
  return `<div class="verify" id="s-verify"><div class="vrow"><button class="sm ghost" data-tool="verify"
      title="Check the out.mp4 file: size, 24 fps, sound, length and loudness (python make_video.py verify ${esc(v.name)}). It doesn't approve anything.">${ic("check",13)} ${r?"Verify again":"Verify the file"}</button>
      ${chip}<span id="tout-verify" role="status"></span></div>
    ${r?`<details class="vres"${bad||r.stale?" open":""}><summary>${r.preview?"preview":"final"} &middot; checked ${when(r.when)}${r.stale?` &middot; <b class="stale">the video changed since</b>`:""}</summary>
      ${r.info?`<p class="note">${esc(r.info)}</p>`:""}
      ${r.problems.map(x=>`<div class="ck problem">${ic("alert",13)} ${esc(x)}</div>`).join("")}
      ${r.warnings.map(x=>`<div class="ck warning">note: ${esc(x)}</div>`).join("")}</details>`:""}</div>`;
}
async function runTool(name,kind){
  const b=document.querySelector(`[data-tool="${kind}"]`), o=$("#tout-"+kind); if(!b) return;
  b.disabled=true; const was=b.innerHTML; b.textContent=kind==="verify"?"Verifying...":"Checking..."; if(o) o.textContent="";
  let r;
  try{r=await (await fetch(`/api/${kind}/${encodeURIComponent(name)}`,{method:"POST",headers:{"X-Dashboard":"1"}})).json()}
  catch(e){r={error:String(e)}}
  if(S.current!==name) return;
  if(r.error){b.disabled=false; b.innerHTML=was; if(o) o.innerHTML=`<pre>${esc(r.error)}</pre>`; return}
  await show(name,true);
  const s=$(kind==="verify"?"#s-verify":"#s-scriptcheck"); if(s) flash(s);
}
let progT=null, wasActive=false;
// the render progress bar, readable by screen readers (a progressbar with its percent)
const bar=(pct,label)=>`<div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}" aria-label="${esc(label)}" data-up="bar"><i style="width:${pct}%"></i></div>`;
// what the screen reader hears (#25): a polite status that changes with the step, the beats done and the minutes
// left, never with each frame (the numbers on screen change every 3 s)
const minsLeft=s=>{if(s==null) return ""; const m=Math.max(1,Math.round(s/60)); return ` About ${m>10?Math.round(m/5)*5:m} min left.`};
const sayBox=t=>`<span class="vh" role="status" data-up="say">${esc(t)}</span>`;
// the progress box is updated in place while it shows the same thing (data-key), so focus on Stop, an open log and
// the screen reader's place survive the 3 s refresh; anything else (it started, stopped, failed) builds it again
function putProg(box,h){
  const t=document.createElement("div"); t.innerHTML=h;
  const nu=t.firstElementChild, old=box.firstElementChild;
  if(!nu||!old||!nu.dataset.key||nu.dataset.key!==old.dataset.key){box.innerHTML=h; return}
  if(old.className!==nu.className) old.className=nu.className;
  nu.querySelectorAll("[data-up]").forEach(n=>{
    const o=old.querySelector(`[data-up="${n.dataset.up}"]`); if(!o) return;
    if(n.dataset.up==="bar"){const v=n.getAttribute("aria-valuenow"); if(o.getAttribute("aria-valuenow")!==v){
      o.setAttribute("aria-valuenow",v); o.firstElementChild.style.width=n.firstElementChild.style.width} return}
    if(n.dataset.up==="pb"){[...n.children].forEach((c,i)=>{const oc=o.children[i]; if(!oc) return;
      if(oc.className!==c.className) oc.className=c.className; if(oc.title!==c.title) oc.title=c.title}); return}
    if(n.tagName==="PRE"||n.dataset.up==="say"){if(o.textContent!==n.textContent) o.textContent=n.textContent; return}
    if(o.innerHTML!==n.innerHTML) o.innerHTML=n.innerHTML});
}
async function pollProgress(name){
  clearTimeout(progT);
  if(S.current!==name) return;
  let p; try{p=await (await fetch("/api/progress/"+encodeURIComponent(name))).json()}catch(e){p={active:false}}
  const box=$("#prog"); if(!box||S.current!==name) return;
  const j=p.job, logOpen=!!box.querySelector("details[open]");
  const busy=(j&&j.running)||(p.active&&!p.stalled&&!(j&&j.stopped));
  let h="";
  if(j&&j.running){
    const pct=p.active&&p.expected?Math.round(100*p.done/p.expected):0, beat=j.kind==="beat"&&p.active;
    const bdone=beat?p.per_beat[j.beat]||0:0, bexp=beat&&V&&V.beats&&V.beats.beats?V.beats.beats[j.beat].frames:0;
    const noFrames=/^voice|^post$|^dub$|^tool_|^undo_|^compare$/.test(j.kind)&&!(p.active&&p.phase.startsWith("joining"));
    const say=`${j.label}: ${p.active&&!noFrames?p.phase+"."+(beat?` Beat ${j.beat}.`:p.beats?` ${p.beats_done||0} of ${p.beats} beats done.`:""):noFrames?"working.":"getting ready."}${!beat?minsLeft(p.seconds_left):""}`;
    h=`<div class="prog" data-key="run|${esc(j.label)}|${noFrames?1:0}"><b>${esc(j.label)}</b> <span data-up="nums">(${j.quality?esc(j.quality)+" quality, ":""}started here ${dur(j.seconds)} ago)
      ${p.active&&!noFrames?` &middot; ${esc(p.phase)} &middot; ${beat&&bexp?`${bdone} / ${bexp} frames`:`${p.done} / ${p.expected} frames (${pct}%)`}`:noFrames?" &middot; working (no frames to count; see the last lines below)...":" &middot; getting ready..."}
      ${!beat&&p.seconds_left!=null?` &middot; about ${dur(p.seconds_left)} left`:""}</span>
      <button class="sm ghost" id="rstop" style="margin-left:8px">Stop</button>${sayBox(say)}
      ${noFrames?"":bar(p.active&&p.phase.startsWith("joining")?100:beat&&bexp?Math.round(100*bdone/bexp):pct,j.label)}
      <details ${logOpen||noFrames?"open":""}><summary>what it's doing (last lines)</summary><pre data-up="log">${esc(j.log)}</pre></details></div>`;
  } else if(j&&j.stopped&&store.get("dismiss:"+j.ended)!=="1"){
    h=`<div class="prog"><b>${esc(j.label)} stopped.</b> ${j.kind==="compare"?"Your video is as it was; the comparison's copies were deleted."
      :"The video is as it was before; the half-drawn frames stay until the next render."}
      <button class="sm ghost" id="rdismiss" style="margin-left:8px">OK</button></div>`;
  } else if(p.active&&!(j&&j.stopped)){
    const pct=p.expected?Math.round(100*p.done/p.expected):0;
    const say=p.stalled?`The render may have stopped: no new frames for ${dur(p.quiet)}.`
      :`Rendering: ${p.phase}. ${p.beats_done} of ${p.beats} beats done.${minsLeft(p.seconds_left)}`;
    h=`<div class="prog ${p.stalled?"stalled":""}" data-key="watch|${p.stalled?1:0}|${esc(p.kind||"")}|${p.per_beat.length}"><b>${p.stalled?"Render stopped?":"Rendering"}${p.kind?" ("+esc(p.kind)+")":""}</b>
    <span data-up="nums">&middot; ${esc(p.phase)} &middot; ${p.done} / ${p.expected} frames (${pct}%) &middot; ${p.beats_done} / ${p.beats} beats done
    ${p.seconds_left!=null&&!p.stalled?` &middot; about ${dur(p.seconds_left)} left`:""}
    ${p.stalled?`<br><small>No new frames for ${dur(p.quiet)}. It may have failed or been stopped; make a new preview, or ask the assistant to look.</small>`:""}</span>${sayBox(say)}
    ${bar(p.phase.startsWith("joining")?100:pct,"Render")}
    <div class="pb" data-up="pb">${p.per_beat.map((n,i)=>`<i class="${n>=(V&&V.beats&&V.beats.beats?V.beats.beats[i].frames:1e9)?"full":n?"part":""}" title="beat ${i}: ${n} frames"></i>`).join("")}</div>
    <small style="color:var(--dim)">Read from the frame files; a render of only some beats counts the others as not done.</small></div>`;
  } else if(j&&j.rc&&!j.stopped&&store.get("dismiss:"+j.ended)!=="1"){
    h=`<div class="prog stalled"><b>${esc(j.label)} failed</b>${j.quality?` (${esc(j.quality)} quality)`:""}. The last lines of its log are below; ask the
      assistant to look if it isn't clear. <button class="sm ghost" id="rdismiss" style="margin-left:8px">Dismiss</button>
      <pre style="margin-top:8px">${esc(j.log)}</pre></div>`;
  }
  putProg(box,h);
  if($("#rstop")) $("#rstop").onclick=async()=>{if(!confirm(j&&/^voice/.test(j.kind)?"Stop making the voice? It may be left half made: the old one is in voice_prev/ if you started over."
      :"Stop this render? The video stays as it was before it started.")) return;
    await fetch("/api/render-stop",{method:"POST",headers:{"X-Dashboard":"1"}}); pollProgress(name)};
  if($("#rdismiss")) $("#rdismiss").onclick=()=>{store.set("dismiss:"+j.ended,"1"); box.innerHTML=""};
  document.querySelectorAll("[data-rbtn]").forEach(b=>b.disabled=busy);
  if(busy){wasActive=true; progT=setTimeout(()=>pollProgress(name),3000); return}
  if(wasActive){wasActive=false; return whenIdle("video",()=>{if(S.current===name) show(name,true)})}   // finished: reload the new video/sheets (after your typing)
  progT=setTimeout(()=>pollProgress(name),15000);
}
async function startRender(name,body,question){
  if(!confirm(question)) return;
  const r=await (await fetch("/api/render/"+encodeURIComponent(name),{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)})).json();
  if(r.error) return alert(r.error);
  wasActive=true; const m=$("#main"); m.scrollTo({top:0,behavior:smooth()}); pollProgress(name);
}
// ---- the other build steps (#33): draft, final, final --fast, post, and a new voice. They start work, never approve.
function buildHtml(v){
  const b=v.build; if(!b||!b.render) return "";
  return `<div class="buildrow" id="s-build"><span class="note">Also:</span>
    <button class="sm ghost" data-build="draft" data-rbtn title="The whole video tiny and rough (180x320): timing, cuts and captions in a minute or two (python make_video.py draft ${esc(v.name)})">${ic("film",13)} Draft</button>
    <button class="sm ghost" data-build="post" data-rbtn ${b.post?"":"disabled"} title="${b.post?`Captions and sound mixed again from the frames already drawn, no redraw (python make_video.py post ${esc(v.name)})`:esc(b.post_why||"needs a render first")}">${ic("music",13)} Captions &amp; mix again</button>
    <button class="sm ghost" data-build="final_fast" data-rbtn title="1080x1920 with the preview lighting: nearly the same look, several times faster without a GPU (python make_video.py final ${esc(v.name)} --fast)">${ic("play",13)} Final (fast)</button>
    <button class="sm" data-build="final" data-rbtn title="The 1080x1920 final, then the file check and the YouTube captions file (python make_video.py final ${esc(v.name)})">${ic("play",13)} Final</button></div>`;
}
function voiceRedoHtml(v){
  const b=v.build; if(!b||!b.voice) return "";
  return `<div class="voiceredo"><div class="subh">${b.has_voice?"Make the voice again":"Make the voice"}</div>
    ${b.fit?`<p class="note"><b>Keep the staging</b> makes a new take fitted to the word times the video already has, so nothing on
      screen moves${b.post?", then makes the captions and mix again":" (make a preview after to hear it in the video)"}. Only some
      words: list them (a name said wrong, one flat line) and only their sentences are redone.</p>
    <p class="vrow"><input type="text" id="vfwords" placeholder="Only these words (optional): Nubi, Tarek" aria-label="Only redo the sentences with these words" style="flex:1;min-width:12em">
      <button class="sm ghost" data-build="voice_fit" data-rbtn>${ic("mic",13)} Keep the staging</button></p>`:""}
    <p class="note"><b>${b.has_voice?"Start over":"Make it"}</b> ${b.has_voice?"makes a brand-new voice: the word timings and captions change, so the staging may stop lining up (run check and make a preview after).":"makes the narration and its word timings from script.txt."}
      It uses the voice in Settings &gt; Voice.${b.has_voice?` The current voice files are copied to <code>voice_prev/</code> first.`:""}</p>
    <p class="vrow"><label for="vrtarget">Length</label> <input type="number" id="vrtarget" min="10" max="300" step="1" value="${Math.round(b.seconds||89)}" style="width:5em"> s
      <button class="sm ${b.has_voice?"ghost":""}" data-build="voice_redo" data-rbtn>${ic("mic",13)} ${b.has_voice?"Start over":"Make the voice"}</button></p></div>`;
}
// The one-shot tools (#26, tools/one_shot.py): each keeps a backup of what it changes and has an Undo while those
// files are still as it left them. They run in the progress box like a render; the sound ones then make the captions
// and mix again when the frames are kept.
const TOOL_INFO={
  stills:["image","See every shot as a few small stills on one sheet, without a full render: a quick look before a long one (a few minutes; bounce/tools/stills.py)."],
  camfeel:["film","Fewer quick cuts and a calmer mix of slow glides, still shots and gentle push-ins instead of a push-in on every shot. Changes plan.json; make a preview after to see it (bounce/tools/plan_camfeel.py)."],
  tape:["mic","A deep voice played back faster, like a tape, on the same word times, so nothing on screen moves. Uses the Kokoro voice (audio_tools/tape_voice.py)."],
  music:["music","An upbeat instrumental made to the video's length, used instead of the shared music. Each run is a new tune (audio_tools/music_gen.py)."]};
function toolsHtml(v){
  const T=v.build&&v.build.tools; if(!T) return "";
  const after=k=>k==="tape"||k==="music"?(v.build.post?" Then the captions and mix are made again.":" Make a preview after to hear it."):"";
  const row=k=>{const t=T[k],[icon,what]=TOOL_INFO[k];
    return `<div class="toolrow"><div><b>${esc(t.label)}</b>${t.done&&t.at?` <span class="tag">last run ${esc(new Date(t.at*1000).toLocaleString())}</span>`:""}
      <p class="note" style="margin:2px 0 0">${esc(what)}${esc(after(k))}${t.ok?"":` <b style="color:var(--warn)">Can't run here: ${esc(t.why)}.</b>`}</p></div>
      <div class="acts"><button class="sm ghost" data-build="tool_${k}" data-rbtn ${t.ok?"":"disabled"}>${ic(icon,13)} ${t.done&&k!=="stills"?(k==="music"?"Another tune":"Run again"):"Run"}</button>
      ${t.done&&k!=="stills"?`<button class="sm ghost" data-build="undo_${k}" data-rbtn ${t.undo?"":"disabled"} title="${esc(t.undo?"Put back what was there before it first ran":t.undo_why||"")}">${ic("redo",13)} Undo</button>`:""}</div></div>`;};
  return `<section id="s-tools"><details ${T.stills.sheet||Object.values(T).some(t=>t.done)?"open":""}><summary><b>Tools</b> <span class="note" style="margin:0">quick stills, a calmer camera, a tape voice, upbeat music</span></summary>
    <p class="note">One-shot tools from the community forks. Each keeps a backup of what it changes, and Undo puts it back as long as nothing has changed it since.</p>
    ${["stills","camfeel","tape","music"].map(row).join("")}
    ${v.stills?`<img class="big" data-single="${v.stills}" src="${v.stills}" alt="quick stills of every shot" style="margin-top:8px">`:""}</details></section>`;
}
// ---- Compare two looks (#81, bounce/tools/compare_looks.py): the same beats rendered twice with two sets of plan.json
// changes, side by side with the voice under them, and the camera numbers. It runs in the progress box like a render,
// on throwaway copies: the video itself is never touched.
const lkSide=(id,C,pick)=>`<select id="${id}" class="lksel">${C.presets.map((p,k)=>`<option value="${k}" ${k===pick?"selected":""}>${esc(p.label)}</option>`).join("")}
  <option value="custom">Something else (plan.json keys)...</option></select>
  <input id="${id}c" class="lkcustom" hidden placeholder='{"camera": "measured", "grade": "rich"}' spellcheck="false">`;
function looksHtml(v){
  const C=v.compare, n=(v.beats&&v.beats.beats||[]).length; if(!C||!n) return "";
  const fmtN=(f,x)=>x==null?"-":f.replace("%+.1f",(x>0?"+":"")+x.toFixed(1)).replace("%.2f",x.toFixed(2)).replace("%d",String(x)).replace("%%","%");
  const row=m=>`<div class="lkres" data-lkid="${esc(m.id)}"><video controls preload="metadata" src="${m.url}"${m.still_url?` poster="${m.still_url}"`:""}></video>
    <div><b>A</b> ${esc(m.a.label)} <span class="note" style="margin:0">vs</span> <b>B</b> ${esc(m.b.label)}
      <div class="note" style="margin:2px 0 6px">${m.beats.length===1?"beat "+m.beats[0]:"beats "+m.beats[0]+"-"+m.beats[m.beats.length-1]} &middot; ${m.seconds} s &middot; ${esc(m.render)} &middot; made ${esc(m.made)}</div>
      <table class="lktab"><tr><th><span class="vh">number</span></th><th>A</th><th>B</th></tr>${C.numbers.map(x=>`<tr><td>${esc(x.label)}</td><td>${fmtN(x.fmt,m.a.numbers[x.key])}</td><td>${fmtN(x.fmt,m.b.numbers[x.key])}</td></tr>`).join("")}</table>
      <button class="sm ghost" data-lkdel="${esc(m.id)}" style="margin-top:6px">${ic("trash",13)} Delete</button></div></div>`;
  return `<section id="s-looks"><details ${C.made.length?"open":""}><summary><b>Compare two looks</b> <span class="note" style="margin:0">the same beats rendered twice, side by side</span></summary>
    <p class="note">Renders the beats you pick twice, once each way, and puts them next to each other with the voice under them,
      plus the camera numbers, so you can judge a camera, an animation style or a grade before you change the video.
      It works on copies: your video stays as it is. A few beats take a minute or two.</p>
    ${C.can?`<div class="lkform">
      <label><span>Beats</span><span class="trow" style="margin:0"><input id="lkfrom" type="number" min="0" max="${n-1}" value="0"> to <input id="lkto" type="number" min="0" max="${n-1}" value="${Math.min(2,n-1)}"></span></label>
      <label><span>A</span>${lkSide("lka",C,0)}</label>
      <label><span>B</span>${lkSide("lkb",C,1)}</label>
      <span class="trow" style="margin:0"><button id="lkgo" data-rbtn>${ic("film",13)} Compare</button><span id="lkout" class="note" role="status"></span></span></div>`
      :`<p class="note">It needs a plan, a voice and word timings first.</p>`}
    ${C.made.map(row).join("")}</details></section>`;
}
function wireLooks(name,v){
  const C=v.compare; if(!C) return;
  ["lka","lkb"].forEach(id=>{const s=$("#"+id); if(s) s.onchange=()=>{$("#"+id+"c").hidden=s.value!=="custom"; if(s.value==="custom") $("#"+id+"c").focus()}});
  const side=id=>{const s=$("#"+id); if(s.value!=="custom") return C.presets[+s.value].over;
    const t=$("#"+id+"c").value.trim()||"{}"; try{const o=JSON.parse(t); if(o&&typeof o==="object"&&!Array.isArray(o)) return o}catch(e){}
    throw new Error(`${id==="lka"?"A":"B"} isn't a JSON object, like {"camera": "measured"}`)};
  if($("#lkgo")) $("#lkgo").onclick=()=>{
    const out=$("#lkout"); out.textContent="";
    let a,b; try{a=side("lka"); b=side("lkb")}catch(e){out.textContent=e.message; return}
    if(JSON.stringify(a)===JSON.stringify(b)){out.textContent="A and B are the same: change something on one side."; return}
    let f=+$("#lkfrom").value, t=+$("#lkto").value; if(t<f) [f,t]=[t,f];
    if(t-f+1>C.max_beats){out.textContent=`At most ${C.max_beats} beats at a time.`; return}
    const run=f===t?String(f):f+"-"+t;
    startRender(name,{kind:"compare",beats:run,a,b},`Render ${f===t?"beat "+f:"beats "+run} twice and put them side by side? (A few minutes; your video stays as it is.)`)};
  document.querySelectorAll("[data-lkdel]").forEach(b=>b.onclick=async()=>{
    if(!confirm("Delete this comparison?")) return;
    const r=await fetch("/api/compare/"+encodeURIComponent(name),{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify({action:"delete",id:b.dataset.lkdel})});
    if(!r.ok) return alert("Could not delete: "+await r.text());
    show(name,true)});
}
// A dub (bounce/tools/dub.py): its own video folder, <source>_<lang>, with one translated line per source beat.
// On a video that can be dubbed the box starts closed; on a dub it's open with its lines to edit.
function dubHtml(v){
  const D=v.dub; if(!D||!D.src) return D&&D.is_dub?`<section id="s-dub"><h3 aria-level="2">Dub</h3><p class="note">A ${esc(D.lang)} dub of
    <b>${esc(D.source)}</b>, but that video's plan or word timings aren't on disk any more, so it can't be made again here.</p></section>`:"";
  const lines=D.is_dub?D.lines:[], signs=D.is_dub?D.signs:{};
  // a dub made before the picker (no voice saved): leave it empty, so its voice is kept unless one is typed
  const keepOld=D.is_dub&&D.made&&!(D.dub_voice&&D.dub_voice.voice);
  const dv=D.is_dub&&D.dub_voice&&D.dub_voice.voice?D.dub_voice.voice:keepOld?"":dubSuggest(D,D.is_dub?D.lang:"")[1];
  const body=`<p class="note">A copy of <b>${esc(D.source)}</b> in another language, staged the same way: one translated line per beat,
      and the words on its signs. It makes the narration with the voice below (Settings &gt; Voice stays as it is), then lines
      the words up, and the new video is previewed and finished like any other.</p>
    ${D.ready?"":`<p class="note" style="color:var(--warn)">${ic("alert",13)} Dubbing isn't set up yet: it needs <b>faster-whisper</b> to line up the words.
      Run <code>python setup_check.py --dub</code> once (a few hundred MB), then restart the dashboard.</p>`}
    ${!D.is_dub&&D.dubs.length?`<p class="note">Dubs so far: ${D.dubs.map(x=>`<a href="#${esc(x.name)}">${esc(x.lang)} (${esc(x.name)})</a>`).join(", ")}.
      To change one, open it.</p>`:""}
    <p class="vrow"><label for="dublang">Language</label> <input id="dublang" value="${esc(D.is_dub?D.lang:"")}" placeholder="es" maxlength="3" style="width:4.5em"
      ${D.is_dub?"readonly":""} aria-describedby="dublangh"> <small id="dublangh" class="note" style="margin:0">a 2-3 letter code: es, fr, pt, de...${D.is_dub?"":` The new video is called <b>${esc(D.source)}_&lt;code&gt;</b>.`}</small></p>
    <p class="vrow"><label for="dubvoice">Voice</label> <input id="dubvoice" value="${esc(dv)}" placeholder="${keepOld?"(keep the voice it has)":"es-MX-JorgeNeural"}" maxlength="80" spellcheck="false"
      style="flex:1;min-width:12em;max-width:22em" aria-describedby="dubvoiceh"> <small id="dubvoiceh" class="note" style="margin:0">a voice id that speaks the
      language: edge (free, online) like <code>es-MX-JorgeNeural</code>, Kokoro (offline) like <code>em_alex</code>, or an ElevenLabs id.
      Settings voice: ${esc(D.provider)}${D.voice?` <code>${esc(D.voice)}</code>`:""}.</small></p>
    <p class="note" id="dubvwarn" role="status" style="color:var(--warn)"></p>
    <ol class="dublines">${D.src.beats.map((t,i)=>`<li><label for="dub${i}"><small>${esc(t)}</small></label>
      <textarea id="dub${i}" rows="1" data-dubline>${esc(lines[i]||"")}</textarea></li>`).join("")}</ol>
    ${D.src.signs.length?`<div class="subh">Signs</div><div class="dubsigns">${D.src.signs.map((s,i)=>`<label>${esc(s)}
      <input data-dubsign="${esc(s)}" value="${esc(signs[s]||"")}" placeholder="(keep it)"></label>`).join("")}</div>`:""}
    <p class="vrow"><button class="sm" id="dubgo" data-rbtn ${D.ready?"":"disabled"}>${ic("mic",13)} ${D.is_dub?(D.made?"Save and make the dub again":"Save and make the dub"):"Make the dub"}</button>
      <span id="dubmsg" role="status"></span></p>`;
  return D.is_dub?`<section id="s-dub"><h3 aria-level="2">Dub: ${esc(D.lang)}</h3>${body}</section>`
    :`<section id="s-dub"><details><summary><b>Dub into another language</b></summary>${body}</details></section>`;
}
// The dub's voice (audio_tools/make_voice.py guess_provider / voice_lang, the same rules): whose it is and the
// language it speaks ("*" = many, null = can't tell).
function dubVoiceInfo(D,id){
  id=(id||"").trim().split(" ")[0];
  if(/^[a-z]{2,3}-[A-Za-z]{2,4}(-[A-Za-z]+)*-\w+Neural$/.test(id)) return {provider:"edge",lang:/Multilingual/.test(id)?"*":id.split("-")[0].toLowerCase()};
  if(/^[a-z][a-z]_[a-z]+$/.test(id)) return {provider:"kokoro",lang:(D.voices&&D.voices.kokoro_prefix[id[0]])||null};
  if(id) return {provider:"elevenlabs",lang:"*"};
  return {provider:D.provider,lang:D.voice?dubVoiceInfo(D,D.voice).lang:null};
}
function dubSuggest(D,lang){
  const s=D.voices&&D.voices.suggest[lang];
  return s||[D.provider,D.voice];
}
function dubVoiceWarn(D){
  const w=$("#dubvwarn"), vi=$("#dubvoice"); if(!w||!vi) return "";
  const lang=$("#dublang").value.trim().toLowerCase(), id=vi.value.trim()||D.voice, x=dubVoiceInfo(D,vi.value);
  let t="";
  if(!vi.value.trim()&&D.is_dub&&D.made){w.innerHTML=""; return ""}       // keeps the voice it was made with
  if(lang&&x.provider==="kokoro"&&D.voices&&!D.voices.kokoro_langs.includes(lang)) t=`Kokoro can't speak "${lang}": pick an edge voice${dubSuggest(D,lang)[0]==="edge"?` like ${dubSuggest(D,lang)[1]}`:""}.`;
  else if(lang&&x.lang&&x.lang!=="*"&&x.lang!==lang) t=`${id} speaks "${x.lang}", but this dub is "${lang}": it would read the translation with the wrong accent.${dubSuggest(D,lang)[1]!==id?` Try ${dubSuggest(D,lang)[1]}.`:""}`;
  w.innerHTML=t?`${ic("alert",13)} ${esc(t)}`:"";
  return t;
}
function wireDub(v){
  const D=v.dub, b=$("#dubgo"); if(!D||!b) return;
  const vi=$("#dubvoice"), li=$("#dublang");
  let picked=D.is_dub&&D.dub_voice&&!!D.dub_voice.voice;    // typed by hand: the language box doesn't change it
  if(vi){vi.oninput=()=>{picked=true; dubVoiceWarn(D)};
    li.addEventListener("input",()=>{const l=li.value.trim().toLowerCase(); if(!picked) vi.value=dubSuggest(D,l)[1]||""; dubVoiceWarn(D)});
    dubVoiceWarn(D)}
  b.onclick=async()=>{
    const msg=$("#dubmsg"), lang=$("#dublang").value.trim().toLowerCase();
    const voice=vi?vi.value.trim():"", vx=dubVoiceInfo(D,voice), vname=voice||D.voice, warn=dubVoiceWarn(D);
    const beats=[...document.querySelectorAll("[data-dubline]")].map(t=>t.value.trim()), signs={};
    document.querySelectorAll("[data-dubsign]").forEach(i=>{if(i.value.trim()) signs[i.dataset.dubsign]=i.value.trim()});
    const empty=beats.findIndex(x=>!x);
    if(!/^[a-z]{2,3}$/.test(lang)){msg.innerHTML=`<b style="color:var(--bad)">The language is a 2-3 letter code, like es.</b>`; return}
    if(empty>=0){msg.innerHTML=`<b style="color:var(--bad)">Beat ${empty} has no translated line yet.</b>`; $("#dub"+empty).focus(); return}
    const dst=`${D.source}_${lang}`;
    if(voice&&!/^[A-Za-z0-9_\-]{2,80}$/.test(voice)){msg.innerHTML=`<b style="color:var(--bad)">The voice is a voice id, like es-MX-JorgeNeural.</b>`; vi.focus(); return}
    if(!confirm(`Make the ${lang} dub "${dst}"?\n\n${!voice&&D.is_dub&&D.made?"It keeps its voice unless the lines changed (then: "+dubSuggest(D,lang).join(" ")+").":`It makes a new voice with ${vx.provider} (${vname})${voice?"":" from Settings > Voice"}${D.is_dub&&D.made?" if the lines or the voice changed":""}.`}${warn?"\n\nCareful: "+warn:""}${vx.provider==="edge"?"\n\nAn edge voice sends the translated script to Microsoft to read it.":""}\n\nThen it lines the words up and copies the staging from ${D.source}. A few minutes; no pictures are drawn yet.${D.is_dub&&D.made?"\n\nChanged lines or a new voice get a new voice; the old one is copied to voice_prev/ first.":""}\n\nThe assistant can't hear audio: listen to it yourself.`)) return;
    b.disabled=true; msg.textContent="Starting...";
    let r; try{r=await (await fetch("/api/dub/"+encodeURIComponent(D.source),{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},
      body:JSON.stringify({lang,beats,signs,voice})})).json()}catch(e){r={error:String(e)}}
    if(r.error){b.disabled=false; msg.innerHTML=`<b style="color:var(--bad)">${esc(r.error)}</b>`; return}
    if(r.dub&&r.dub!==v.name) location.hash="#"+r.dub;        // its progress shows on the dub's own page
    else{wasActive=true; $("#main").scrollTo({top:0,behavior:smooth()}); pollProgress(v.name)}
  };
}
function wireBuild(v,name,B){
  wireDub(v);
  const b=v.build||{}, cw=checkWarn(B), keep="\n\nThe current video is kept, so you can compare the two.";
  const Q={
    draft:()=>[{},`Make a draft of "${name}"?\n\nThe whole video at 180x320 with rough lighting, in a minute or two: for checking timing, cuts and captions. It replaces out.mp4, and the next preview redraws every beat.${keep}`+cw],
    post:()=>[{},`Make the captions and sound mix again for "${name}"?\n\nNo redraw: the frames already drawn are joined again with the current captions, music and sound settings (about a minute).${keep}`],
    final:()=>[{},`Render the final video of "${name}" (1080x1920)?\n\nIt usually takes 5-30+ minutes, longer for long videos or without a GPU. ${b.jobs} beat${b.jobs>1?"s":""} render at the same time (Settings > Rendering). When it's done, the file is verified and the YouTube captions file is made.\n\nIt doesn't approve anything: that stays with you.${keep}`+cw],
    final_fast:()=>[{},`Render a fast final of "${name}" (1080x1920, preview lighting)?\n\nIt looks nearly the same and is several times faster without a GPU. ${b.jobs} beat${b.jobs>1?"s":""} render at the same time (Settings > Rendering). When it's done, the file is verified and the YouTube captions file is made.\n\nIt doesn't approve anything: that stays with you.${keep}`+cw],
    voice_fit:()=>{const w=($("#vfwords").value||"").split(/[\s,]+/).filter(Boolean);
      return [{words:w},`Make a new voice for "${name}" fitted to its word times${w.length?`, only the sentences with: ${w.join(", ")}`:""}?\n\nNothing on screen moves.${b.post?" Then the captions and mix are made again (no redraw).":" Make a preview after to hear it in the video."}\n\nThe assistant can't hear audio: listen to it yourself.`]},
    voice_redo:()=>{const t=+$("#vrtarget").value;
      return [{target:t},b.has_voice?`Start the voice of "${name}" over, about ${t} s long?\n\nThe word timings and captions change, so the staging may stop lining up with the words: run check and make a preview after.\n\nThe current voice files (including your own recording, if vo_raw is one) are copied to voice_prev/ first.`
        :`Make the voice of "${name}", about ${t} s long?`]},
    tool_stills:()=>[{},`Make quick stills of "${name}"?\n\nA few small stills from every shot on one sheet (stills.jpg), drawn with Blender at a small size: a few minutes, no full render. Nothing in the video changes.`],
    tool_camfeel:()=>[{},`Give "${name}" a calmer camera?\n\nIt drops cuts that come too quickly and gives the shots a mix of slow glides, still shots and gentle push-ins. It changes plan.json (a backup is kept, and Undo puts it back). Run check and make a preview after to see it.`],
    tool_tape:()=>[{},`Make a tape voice for "${name}"?\n\nA deep Kokoro voice played back faster, placed on the same word times so nothing on screen moves. The current voice is kept as a backup, and Undo puts it back.${b.post?" Then the captions and mix are made again (no redraw).":" Make a preview after to hear it in the video."}\n\nThe assistant can't hear audio: listen to it yourself.`],
    tool_music:()=>[{},`Make ${b.tools&&b.tools.music.done?"another upbeat tune":"upbeat music"} for "${name}"?\n\nAn instrumental the length of the video, used instead of the shared music. ${b.tools&&b.tools.music.done?"The track from before the first tune is still kept":"Its own music track, if it has one, is kept as a backup"}, and Undo puts it back.${b.post?" Then the captions and mix are made again (no redraw).":" Make a preview after to hear it in the video."}`],
    undo_camfeel:()=>[{},`Undo the calmer camera on "${name}"?\n\nplan.json goes back to how it was before. Make a preview after to see it.`],
    undo_tape:()=>[{},`Undo the tape voice on "${name}"?\n\nThe voice and its word timings go back to how they were.${b.post?" Then the captions and mix are made again.":""}`],
    undo_music:()=>[{},`Undo the upbeat music on "${name}"?\n\nIt goes back to the music it had before.${b.post?" Then the captions and mix are made again.":""}`]};
  document.querySelectorAll("[data-build]").forEach(el=>el.onclick=()=>{
    const k=el.dataset.build, [body,q]=Q[k](); startRender(name,Object.assign({kind:k},body),q)});
}
function checkWarn(B){
  const c=B&&B.check;
  if(!c) return "\n\nNote: check hasn't been run here yet.";
  if(c.stale) return "\n\nNote: plan.json changed since the last check.";
  if(c.total) return `\n\nNote: the last check found ${c.total} problem(s).`;
  return "";
}
// ---- "Note at this moment": the note carries the player's time and the beat that moment falls in, so the
// assistant knows exactly which second (and which beat of plan.json) you meant.
function beatAt(B,t){
  if(!B||!B.beats||!B.beats.length) return null;
  const hit=B.beats.find(b=>t>=b.t0&&t<b.t1);
  if(hit) return hit.i;
  const last=B.beats[B.beats.length-1];
  return t>=last.t1?last.i:B.beats[0].i;          // the tail of the video, or before the first beat starts
}
function wireAtNote(name,B){
  const btn=$("#atbtn"),box=$("#atbox"),txt=$("#attext"),where=$("#atwhere"),vid=$("#mainvid");
  if(!btn||!vid) return;
  let at=0;
  btn.onclick=()=>{
    vid.pause(); at=vid.currentTime||0;
    const bi=beatAt(B,at);
    where.innerHTML=`Note at <b>${fmt(at)}</b>${bi!=null?` &middot; beat ${bi}`:""}`;
    box.style.display="flex"; txt.focus();
  };
  $("#atsave").onclick=()=>{const tx=txt.value.trim();
    if(tx) post(name,{action:"add",text:tx,t:+at.toFixed(1),beat:beatAt(B,at)})};
}
// the captions <track> (#25): the video's captions.srt as WebVTT (GET /vtt/<video>), when it has one. Off until
// you turn it on in the player: the rendered video has its own captions burned in.
const vtt=v=>v.upload&&v.upload.srt?`<track kind="captions" label="Captions" src="/vtt/${encodeURIComponent(v.name)}">`:"";
function playAt(url,t){
  // the page's own player when it's on screen (wide windows: it stays in view), else the small corner player
  const mv=$("#mainvid"), box=mv&&mv.getBoundingClientRect();
  const onScreen=box&&box.height>0&&box.top>-box.height/2&&box.bottom<innerHeight+box.height/2;
  const vid=onScreen?mv:$("#minivid");
  if(!onScreen){if(!vid.src.endsWith(url)){vid.src=url;   // the corner player gets the same captions track
      vid.querySelectorAll("track").forEach(x=>x.remove()); const tr=mv&&mv.querySelector("track"); if(tr) vid.appendChild(tr.cloneNode());}
    mini.open()}
  const go=()=>{vid.currentTime=t; vid.play()};
  if(vid.readyState>=1) go(); else vid.addEventListener("loadedmetadata",go,{once:true});
}
// the small corner player is a dialog (tools/dash/dialog.js): focus goes to its video, Esc or the x closes it
// and focus goes back to the play button that opened it
const mini=dialog($("#mini"),{label:"Video player",display:"block",focus:"#minivid",onClose:()=>$("#minivid").pause()});

export {reveal, flash, show, mini};
