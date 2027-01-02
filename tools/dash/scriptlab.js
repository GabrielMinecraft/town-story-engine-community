// The Script lab (#32): write or paste a script and watch the script check as you type, before anything is voiced.
// Each pause in typing sends the text to POST /api/scriptlab (tools/dashsrv/prefs.py script_lab: scriptcheck.check() in
// memory, nothing written). It shows the word budget, the hook window (what's heard in the first 3 s), a timeline of
// the sentences with the danger deadline and the reveal window, the check's lines, and the scorecard.
// Drafts live in this browser (localStorage "scriptLab", and "scriptLab:<video>" while a video's script has unsaved
// changes). #@scriptlab/<video> opens a video's script.txt; Save
// writes it back through the video page's editor code (scriptedit.js saveScript: refuses if the file changed since,
// keeps script.prev.txt). A video with a planning doc keeps its scorecard there (/api/score); a draft keeps its own.

import {S, $, esc, store, ic, setNav} from "./core.js";
import {renderList} from "./list.js";
import {saveScript, staleText, plain} from "./scriptedit.js";

const KEY="scriptLab", LENGTHS=[["","As long as it reads"],["30","30 s"],["45","45 s"],["60","60 s"],["90","90 s"],["120","120 s"]];
const LV={FAIL:"bad",WARN:"warn",LOOK:"look",PASS:"ok"};
const STARTER="In this town, ";
const mmss=t=>`${Math.floor(t/60)}:${String(Math.floor(t%60)).padStart(2,"0")}`;

let D=null;          // the draft: {text, target, video, saved (the video's script.txt as loaded), mtime, scores}
let V=null;          // the video it came from (/api/video/<name>), or null
let R=null, seq=0, timer=0;

// One slot per script: "scriptLab" is the new draft, "scriptLab:<video>" a video's script while you change it, so
// switching between them never loses anything. A video's slot goes once it's saved (unless it holds draft scores).
const slot=v=>v?KEY+":"+v:KEY;
const loadDraft=v=>{try{return JSON.parse(store.get(slot(v))||"null")}catch(e){return null}};
const fresh=()=>({text:STARTER,target:"45",video:null,saved:null,mtime:null,scores:{},rubric:null});
const dirty=()=>!!D.video&&D.saved!==null&&D.text.trim()!==D.saved.trim();
const keep=()=>store.set(slot(D.video),D.video&&!dirty()&&!Object.keys(D.scores||{}).length?null:JSON.stringify(D));

async function showScriptLab(name){
  S.current=null; setNav("scriptlab"); renderList(false);
  const vid=name||null; V=null; R=null;
  D=loadDraft(vid); if(D&&(D.video||null)!==vid) D=null;              // a slot is only ever its own script
  D=D||(vid?{...fresh(),video:vid,target:""}:fresh());
  // Old browser-only cards have no version; preserve their answers under the old rubric.
  D.scores=D.scores||{}; D.rubric=D.rubric??(Object.keys(D.scores).length?1:null);
  if(D.video){
    try{V=await (await fetch("/api/video/"+encodeURIComponent(D.video))).json()}catch(e){V=null}
    if(!location.hash.startsWith("#@scriptlab")) return;
    if(!V||V.error){V=null; D.video=null; D.saved=null}
    else if(D.saved===null||!dirty()){D.text=V.script||""; D.saved=V.script||""; D.mtime=V.script_mtime??null}   // your unsaved edits stay
  }
  keep(); page(); check(true);
  if(V&&dirty()&&(V.script_mtime??null)!==D.mtime)
    msg(`<code>${esc(D.video)}/script.txt</code> changed since the lab opened it (the assistant or another tab?), so Save will refuse. Copy your version, then open it again.`,true);
}

function page(){
  const vids=(S.VIDS||[]).map(v=>v.name).sort();
  $("#main").innerHTML=`<div class="page"><div class="phead"><div><h1>Script lab</h1>
      <p class="sub">Write or paste a script and the script check follows as you type, before anything is voiced. Nothing is saved
        to a video until you press <b>Save</b>.</p></div></div>
    <div class="labbar">
      <label>Script <select id="labvid"><option value="">Your draft (this browser only)</option>
        ${vids.map(n=>`<option value="${esc(n)}"${n===D.video?" selected":""}>${esc(n)}</option>`).join("")}</select></label>
      <label>Length <select id="labtgt">${LENGTHS.map(([v,l])=>`<option value="${v}"${String(D.target||"")===v?" selected":""}>${l}</option>`).join("")}</select></label>
      ${D.video?`<button class="sm" id="labsave">${ic("check",13)} Save to ${esc(D.video)}</button><a class="btn sm ghost" href="#${encodeURIComponent(D.video)}">${ic("film",13)} Its page</a>`
        :`<button class="sm ghost" id="labnew">${ic("plus",13)} Start over</button>`}
      <button class="sm ghost" id="labcopy">Copy</button>
      <span id="labmsg" role="status"></span></div>
    <div class="lab">
      <div class="labl">
        <textarea id="labtext" spellcheck="true" aria-label="The script" aria-describedby="labstat">${esc(D.text)}</textarea>
        <div id="labstat" class="labstat" aria-live="polite"></div>
        <div id="labtime"></div>
      </div>
      <div class="labr">
        <section id="labhook"></section>
        <section id="labcheck"><h3 aria-level="2">Script check</h3><p class="note">Checking...</p></section>
        <section id="labscore"></section>
      </div>
    </div></div>`;
  const ta=$("#labtext");
  ta.oninput=()=>{D.text=ta.value; keep(); clearTimeout(timer); timer=setTimeout(()=>check(),350); saveState()};
  $("#labtgt").onchange=e=>{D.target=e.target.value; keep(); check(true)};
  $("#labvid").onchange=e=>{const n=e.target.value; location.hash=n?"#@scriptlab/"+encodeURIComponent(n):"#@scriptlab"};   // each keeps its own slot
  if($("#labnew")) $("#labnew").onclick=()=>{if(D.text.trim()&&D.text.trim()!==STARTER.trim()&&!confirm("Throw this draft away and start again?")) return;
    D=fresh(); keep(); page(); check(true)};
  $("#labcopy").onclick=async()=>{try{await navigator.clipboard.writeText(D.text); msg("Copied.")}catch(e){ta.select(); msg("Press Ctrl+C to copy.")}};
  if($("#labsave")) $("#labsave").onclick=save;
  saveState(); scoreBox();
}
function msg(h,bad){const m=$("#labmsg"); if(m) m.innerHTML=bad?`<b style="color:var(--bad)">${h}</b>`:h}
function saveState(){
  const b=$("#labsave"); if(!b) return;
  b.disabled=!dirty(); b.title=dirty()?"Write this into its script.txt (the old one is kept as script.prev.txt)":"No changes from its script.txt";
}

async function check(now){
  const n=++seq, body={text:D.text,target:D.target?+D.target:null,video:D.video,rubric_version:D.rubric};
  let r; try{r=await (await fetch("/api/scriptlab",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)})).json()}
  catch(e){r={error:"The dashboard server didn't answer."}}
  if(n!==seq||!location.hash.startsWith("#@scriptlab")) return;   // a newer check is on its way, or you left
  R=r; draw(); scoreBox();
}

function draw(){
  const r=R, st=$("#labstat"); if(!st) return;
  if(r.error){st.innerHTML=`<b style="color:var(--bad)">${esc(r.error)}</b>`; return}
  const i=r.info, cap=r.budget, pct=Math.min(1.2,i.words/Math.max(1,cap)), over=i.words>cap*1.05;
  const col=over?"var(--bad)":i.words>cap?"var(--warn)":"var(--ok)";
  const len=D.target?`${D.target} s`:r.from_doc?`${i.target} s (its planning doc)`:`~${i.target} s (as it reads)`;
  st.innerHTML=`<div class="labnums"><b style="color:${col}">${i.words}</b> of ${cap} words for ${esc(len)}
      &middot; ${i.sentences} sentence${i.sentences===1?"":"s"} &middot; about ${Math.round(i.seconds)} s ${i.real_times?"(the voice's real times)":`at ${r.wps} words a second`}</div>
    <div class="bar" title="the word budget: a ceiling, fewer is fine"><i style="width:${Math.round(Math.min(1,pct)*100)}%;background:${col}"></i></div>
    ${over?`<p class="note" style="color:var(--bad);margin:0">Over the budget by ${i.words-cap} words: cut to ${cap} or fewer.</p>`:""}`;
  timeline(r); hook(r);
  const sum=`${r.fails} fail &middot; ${r.warns} warn${r.looks?` &middot; ${r.looks} to check by eye`:""}`;
  $("#labcheck").innerHTML=`<h3 aria-level="2">Script check <span class="n">${sum}</span></h3>
    <p class="note">The script skill's rules: FAIL is a hard rule, WARN a target you can break on purpose, LOOK means read it yourself.
      The same check as <code>python make_video.py scriptcheck</code>; it doesn't approve anything.</p>
    <ul class="tcheck">${r.lines.map(x=>`<li class="${LV[x.level]||""}"><b>${x.level}</b><span><i>${esc(x.what)}</i>: ${esc(x.detail)}</span></li>`).join("")}</ul>`;
}

// What's heard before a thumb scrolls on: the first 3 seconds, and the first sentence against its 12-word limit.
function hook(r){
  const L=r.limits, first=r.sentences[0], all=r.sentences.map(s=>s.text).join(" ").split(/\s+/).filter(Boolean);
  const n=Math.round(L.hook_secs*r.wps), heard=all.slice(0,n).join(" "), rest=all.slice(n,n+8).join(" ");
  const rule=first&&/^in this (town|world),/i.test(first.text);
  $("#labhook").innerHTML=`<h3 aria-level="2">The hook</h3>${first?`<p class="labheard"><mark>${esc(heard)}</mark> <span>${esc(rest)}${all.length>n+8?" ...":""}</span></p>
    <p class="note" style="margin:0">Highlighted: what's heard in the first ${L.hook_secs} seconds (about ${n} words). The first sentence is
      <b style="color:${first.words<=L.first_max?"var(--ok)":"var(--warn)"}">${first.words} words</b> (${L.first_max} or fewer: the rule and what it costs)${rule?".":`,
      and it has to start <b style="color:var(--bad)">"In this town,"</b> or <b style="color:var(--bad)">"In this world,"</b>.`}</p>`
    :`<p class="note">Start with <b>"In this town,"</b> and the rule, in 12 words or fewer.</p>`}`;
}

// The sentences along the clock: each one's length (amber past 12 words, red past 16, the two-picture sentence),
// the hook's first 3 s, the danger deadline and the reveal window.
function timeline(r){
  const box=$("#labtime"), L=r.limits, ss=r.sentences; if(!box) return;
  if(!ss.length){box.innerHTML=""; return}
  const end=Math.max(r.info.seconds,r.info.target,1), x=t=>Math.min(100,100*t/end).toFixed(2)+"%";
  const total=r.info.words, revA=r.info.seconds*L.reveal[0]/100, revB=r.info.seconds*L.reveal[1]/100;
  const cls=s=>s.words>L.sent_long?"bad":s.words>L.sent_max?"warn":"ok";
  box.innerHTML=`<h3 aria-level="2" style="margin:14px 0 6px">The timeline <span class="n">${total} words</span></h3>
    <div class="labtl" role="img" aria-label="The sentences over ${Math.round(end)} seconds">
      <i class="hk" style="left:0;width:${x(L.hook_secs)}" title="the first ${L.hook_secs} s"></i>
      <i class="rv" style="left:${x(revA)};width:calc(${x(revB)} - ${x(revA)})" title="the reveal window (${L.reveal[0]}-${L.reveal[1]}% of the words)"></i>
      ${ss.map((s,k)=>{const e=k+1<ss.length?ss[k+1].at:r.info.seconds;return `<b class="${cls(s)}" style="left:${x(s.at)};width:calc(${x(e)} - ${x(s.at)})" title="${esc(`${Math.round(s.at)} s, ${s.words} words: ${s.text}`)}"></b>`}).join("")}
      <em class="dg" style="left:${x(L.danger_by)}" title="${r.script_version===1?"someone the narrator loves in danger":"aim to establish personal stakes"} by ${L.danger_by} s"></em>
      ${r.info.target<end?`<em class="tg" style="left:${x(r.info.target)}" title="the ${r.info.target} s length"></em>`:""}
    </div>
    <div class="labkey"><span><i class="hk"></i> first ${L.hook_secs} s</span><span><em class="dg"></em> stakes by ${L.danger_by} s</span>
      <span><i class="rv"></i> optional reveal ${L.reveal[0]}-${L.reveal[1]}%</span><span><b class="warn"></b> over ${L.sent_max} words</span><span><b class="bad"></b> over ${L.sent_long}: split it</span></div>
    <ol class="labss">${ss.map((s,k)=>{const cut=k>0&&s.at>L.danger_by&&ss[k-1].at<=L.danger_by;   // the deadline falls before this one
      return `${cut?`<li class="labcut"><span class="t">${mmss(L.danger_by)}</span><span></span><span class="s">${r.script_version===1?"Someone the narrator loves should be in danger by here.":"Aim to establish personal stakes by here."}</span></li>`:""}
      <li class="${cls(s)}"><span class="t">${mmss(s.at)}</span>
      <span class="w">${s.words}</span><span class="s">${k===0?"<small>hook</small> ":""}${esc(s.text)}</span></li>`}).join("")}</ol>`;
}

// The scorecard: the video's planning doc when it has one (saved there), else this draft's own (in the browser).
function scoreBox(){
  const box=$("#labscore"); if(!box) return;
  const doc=V&&V.scorecard&&V.plan_doc;
  const rubric=R?.rubrics?.[D.rubric??R.rubric_default_version];
  if(!doc&&!rubric){box.innerHTML=`<h3 aria-level="2">Scorecard</h3><p class="note">${R?.error?"Could not load the scorecard.":"Loading rubric…"}</p>`;return}
  const items=doc?V.scorecard.items:rubric.questions.map(([q,opts],k)=>({n:k+1,q,opts,score:D.scores[k+1]??null,note:""}));
  const version=doc?V.scorecard.version:rubric.version, max=doc?V.scorecard.max:rubric.max;
  const writeAt=doc?V.scorecard.write_at:rubric.write_at;
  const scored=items.filter(i=>i.score!==null&&i.score!==undefined), tot=scored.reduce((a,i)=>a+i.score,0);
  const total=doc?V.scorecard.total:scored.length===items.length?tot:null;
  const hooks=doc?[]:rubric.hook_rows.map(n=>items[n-1].score);
  const hook=doc?V.scorecard.hook:version===1?"legacy":hooks.includes(0)?"fail":hooks.includes(null)?"pending":"pass";
  const col=hook==="fail"?"var(--bad)":total==null?"var(--dim)":total>=19?"var(--ok)":total>=writeAt?"var(--accent)":"var(--bad)";
  box.innerHTML=`<h3 aria-level="2">Scorecard <span class="scoretot" style="color:${col}">${total??"?"}<small>/${max}</small></span></h3>
    <div class="bar" style="max-width:420px"><i style="width:${Math.round((total??0)/max*100)}%;background:${col}"></i></div>
    <p class="note">${version===1?"Legacy rubric (v1): 15+ of 22.":`Story rubric (v2): ${writeAt}+ of ${max} and no zero on hook questions 1–3. Production difficulty is separate.`} Score it yourself;
      ${doc?`saved to <code>${esc(V.plan_doc.path)}</code>.`:"this draft's scores stay in this browser."} ${scored.length<11?`${scored.length} of 11 scored${scored.length?`; ${tot} points so far`:""}.`:""}${doc&&V.scorecard.has_breakdown&&!V.scorecard.complete&&V.scorecard.recorded_total!=null?` Previous score: ${V.scorecard.recorded_total}/${max}.`:""}</p>
    ${version===2?`<p class="note" style="color:${hook==="fail"?"var(--bad)":hook==="pass"?"var(--ok)":"var(--dim)"}">${hook==="fail"?"Hook needs revision before writing, regardless of total.":hook==="pass"?"Hook checks passed.":"Score all three hook questions to check readiness."}</p>`:""}
    <div class="sc">${items.map(i=>`<div class="sq"><span class="sn">${i.n}</span><span class="sqq">${esc(i.q)}${i.note?`<small>${esc(i.note)}</small>`:""}</span>
      <span class="sb">${i.opts.map((o,k)=>`<button class="sm ${i.score===k?"on s"+k:"ghost"}" data-lsq="${i.n}" data-lsv="${k}" title="${k}: ${esc(o)}">${k} &middot; ${esc(o)}</button>`).join("")}</span></div>`).join("")}</div>`;
  box.querySelectorAll("[data-lsq]").forEach(b=>b.onclick=async()=>{
    const n=+b.dataset.lsq, k=+b.dataset.lsv, cur=items[n-1].score, score=cur===k?null:k;
    if(!doc){D.rubric=version; if(score===null) delete D.scores[n]; else D.scores[n]=score; keep(); scoreBox(); return}
    const r=await fetch("/api/score/"+encodeURIComponent(D.video),{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},
      body:JSON.stringify({n,score,version})});
    if(!r.ok){msg("Couldn't save the score: "+esc(await r.text()),true); return}
    V.scorecard=await r.json(); scoreBox();
  });
}

async function save(){
  if(!D.video||!dirty()) return;
  if(!D.text.trim()){msg("The script is empty.",true); return}
  const voiced=!!(V&&V.build&&V.build.has_voice), planned=!!(V&&V.vsettings), w=staleText(voiced,planned);
  if(!confirm(`Save this script to "${D.video}"?${w?"\n\n"+plain(w):""}\n\nThe old one is kept as script.prev.txt.`)) return;
  const b=$("#labsave"); b.disabled=true; msg("Saving...");
  const r=await saveScript(D.video,D.text,D.mtime);
  if(r.error){msg(esc(r.error),true); saveState(); return}
  D.saved=D.text; D.mtime=r.mtime; keep(); saveState();
  msg(`Saved to <code>${esc(D.video)}/script.txt</code>.${r.voice?" The voice still says the old words: make it again from its page when the script is done.":""}${r.plan?" Changed lines need their beats staged again.":""}`);
  check(true);
}

export {showScriptLab};
