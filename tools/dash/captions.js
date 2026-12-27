// The video page's caption word editor (#28): the voice's waveform with each caption word drawn at its time. Drag a
// word (or its start or end edge) into place, listen to the bit under it, and Save. /api/captions/<video> (GET: the
// words and times; POST {changes:[{i,start,end}], mtime}: save; POST .../undo: put back the aligner's times), all in
// tools/captime.py: words stay in order and inside the voice, a moved word leaves timings.json "guessed", and the
// first fix keeps the old file as timings_before_captions.json. The captions in the video change at the next
// preview, final or "Captions & mix again" (post).
//
// Keys (on the strip): left / right move the word 50 ms (Shift 10 ms), Ctrl+left / right move its end (shorter or
// longer), [ and ] pick the word before or after, G the next guessed one, Space plays the word, Enter from a second
// before it, + and - zoom in and out. Ctrl+wheel (a trackpad pinch) or two fingers zoom where you point, Shift+wheel
// or a sideways swipe scrolls. Close up, the waveform is drawn from the voice itself instead of its 10 ms peaks.
// Changes stay on the page until Save; Discard drops them.

import {$, esc, ic} from "./core.js";

const VIEW=[0.5,1,3,6,12];                             // seconds shown across the strip (the zoom buttons)
const VMIN=0.25, VMAX=12;                              // the closest and the widest zoom
const MIN=0.03, EDGE=6;                                // shortest word (s), how close to an edge grabs it (px)
let C=null;                                            // the open editor: {name, d, times, edits, sel, view, t0, ...}
let reopen=null;                                       // {name, i}: open again at this word after the page reloads
let said=null;                                         // {name, html}: what Save or Undo said, shown again after it
let redraw=null;                                       // the video page's own reload (the guessed list changes)

export function captionsHtml(v){
  if(!v.timing||v.timing.error||!(v.audio||[]).some(a=>/vo\.wav/.test(a.label))) return "";
  const g=(v.timing.guessed||[]).length;
  return `<details class="capt" id="s-capt"${reopen&&reopen.name===v.name?" open":""}><summary><b>Fix caption timing</b>
    <span class="note" style="margin:0">${g?`${g} word${g>1?"s":""} placed by guess: drag them into place on the voice`:"Drag any caption word into place on the voice"}</span></summary>
    <div class="captbody"><p class="note">Loading the voice&hellip;</p></div></details>`;
}

const css=k=>getComputedStyle(C&&C.box||document.body).getPropertyValue(k).trim()||"#888";   // the theme's colours
const f2=x=>(+x).toFixed(2);
const T=i=>C.edits.get(i)||C.times[i];               // a word's times, with your unsaved change
const dirty=()=>C&&C.edits.size>0;

export function wireCaptions(v,name,reload){
  redraw=reload||null;
  const box=$("#s-capt"); if(!box) return;
  const open=()=>{ if(!C||C.name!==name||C.box!==box) load(name,box); };   // the page drew itself again: keep your edits
  box.addEventListener("toggle",()=>{ if(box.open) open(); });
  if(box.open) open();
  document.querySelectorAll("[data-gseek]").forEach(b=>{           // the guessed words list: "Fix" opens it there
    const i=+b.dataset.gi; if(isNaN(i)) return;
    b.addEventListener("click",()=>{ box.open=true; reopen={name,i}; if(C&&C.name===name&&C.d) pick(i,true); else open(); });
  });
}

async function load(name,box){
  const body=box.querySelector(".captbody");
  const at=reopen&&reopen.name===name?reopen.i:null; reopen=null;
  const was=C&&C.name===name&&C.d?C:null;             // the same video drawn again: keep the voice and your edits
  stop();
  C={name,box,body,edits:new Map(),sel:0,view:6,t0:0,buf:null,peaks:null,src:null,ctx:was?was.ctx:null,playing:null};
  const me=C;
  const d=await fetch("/api/captions/"+encodeURIComponent(name)).then(r=>r.json()).catch(e=>({error:String(e)}));
  if(C!==me) return;
  if(d.error){ body.innerHTML=`<p class="note">${esc(d.error)}</p>`; return; }
  C.d=d; C.times=d.times.map(x=>x.slice()); C.guessed=new Set(d.guessed);
  C.sel=at!=null&&at<d.words.length?at:d.guessed.length?d.guessed[0]:0;
  if(was){                                            // the voice is the same; your unsaved edits only if nothing was saved
    C.buf=was.buf; C.peaks=was.peaks; C.view=was.view; C.t0=was.t0; C.sel=at??was.sel;
    if(was.d.mtime===d.mtime) C.edits=was.edits;
  }
  body.innerHTML=`<div class="captbar">
      <button class="sm ghost" id="cpprev" title="The word before ( [ )">&larr;</button>
      <span id="cpword" class="captword"></span>
      <button class="sm ghost" id="cpnext" title="The word after ( ] )">&rarr;</button>
      ${d.guessed.length?`<button class="sm ghost" id="cpguess" title="The next word placed by guess (G)">Next guessed</button>`:""}
      <button class="sm ghost" id="cpplay" title="Play just this word (Space)">${ic("play",13)} Word</button>
      <button class="sm ghost" id="cparound" title="Play from a second before it (Enter)">${ic("play",13)} Around it</button>
      <span class="captzoom" title="Zoom: Ctrl+wheel or pinch on the strip, or + and -">${VIEW.map(s=>`<button class="sm ghost${s===C.view?" on":""}" data-cz="${s}">${s} s</button>`).join("")}</span></div>
    <canvas id="cpwave" class="captwave" tabindex="0" aria-label="The voice's waveform with the caption words. Arrow keys move the picked word."></canvas>
    <canvas id="cpall" class="captall" aria-label="The whole voice: click to look somewhere else"></canvas>
    <p class="note captkeys">Drag a word to move it, or its edge to stretch it. On the strip: &larr; &rarr; move it 50 ms (Shift: 10 ms),
      Ctrl+&larr; &rarr; move its end, [ ] the word before or after, Space plays it. Zoom in for fine work: + and &minus;,
      Ctrl+wheel or a pinch zoom where you point, Shift+wheel scrolls. Staging cued to a word (<code>w3</code>)
      moves with it at the next render, and moving a beat's first word changes where that beat starts.</p>
    <div class="captacts"><button class="sm" id="cpsave" disabled>Save</button>
      <button class="sm ghost" id="cpdrop" disabled>Discard</button>
      ${d.undo?`<button class="sm ghost" id="cpundo" title="Put back the times the voice aligner gave every word (timings_before_captions.json)">${ic("redo",13)} Undo all caption fixes</button>`:""}
      <span id="cpmsg" class="note" style="margin:0"></span></div>`;
  wire();
  if(said&&said.name===name){ msg(said.html,true); wirePost(); } said=null;
  if(!C.buf) try{
    const ab=await fetch(d.voice).then(r=>{ if(!r.ok) throw new Error("the voice didn't load"); return r.arrayBuffer(); });
    C.ctx=C.ctx||new (window.AudioContext||window.webkitAudioContext)();
    const buf=await C.ctx.decodeAudioData(ab);
    if(C!==me) return;
    C.buf=buf; C.peaks=peaks(buf);
  }catch(e){ msg("The waveform couldn't be drawn ("+e.message+"); the words can still be moved."); }
  pick(C.sel,true);
}

function peaks(buf){                                   // the loudest point in every 10 ms, all channels together
  const n=Math.ceil(buf.duration*100), out=new Float32Array(n), ch=[];
  for(let c=0;c<buf.numberOfChannels;c++) ch.push(buf.getChannelData(c));
  const per=buf.sampleRate/100;
  for(let k=0;k<n;k++){ let m=0; const a=Math.floor(k*per), b=Math.min(ch[0].length,Math.floor((k+1)*per));
    for(const d of ch) for(let s=a;s<b;s+=2){ const x=Math.abs(d[s]); if(x>m) m=x; }
    out[k]=m; }
  let top=0; for(const x of out) if(x>top) top=x;
  if(top>0) for(let k=0;k<n;k++) out[k]/=top;
  out.top=top||1; out.ch=ch;                           // for drawing close up straight from the samples
  return out;
}

const dur=()=>C.d.duration;
function lim(i){                                       // how far word i may go: its neighbours, and the voice
  return {lo:i>0?T(i-1)[1]:0, hi:i+1<C.times.length?T(i+1)[0]:dur()};
}
function setWord(i,a,b){
  const o=C.d.times[i], r=x=>Math.round(x*1000)/1000;
  a=r(a); b=r(b);
  if(Math.abs(a-o[0])<5e-4&&Math.abs(b-o[1])<5e-4) C.edits.delete(i); else C.edits.set(i,[a,b]);
}
function move(i,dt,how){                               // how: "all" (the whole word), "start" or "end"
  const [a,b]=T(i), {lo,hi}=lim(i);
  if(how==="all"){ const d=Math.max(lo-a,Math.min(hi-b,dt)); setWord(i,a+d,b+d); }
  else if(how==="start") setWord(i,Math.max(lo,Math.min(b-MIN,a+dt)),b);
  else setWord(i,a,Math.max(a+MIN,Math.min(hi,b+dt)));
  draw(); status();
}

function zoom(v,at,frac){                              // at: the time to keep under the same spot (frac of the strip)
  v=Math.max(VMIN,Math.min(VMAX,v));
  if(at==null){ C.view=v; pick(C.sel,true); }
  else{ C.view=v; C.t0=Math.max(0,Math.min(Math.max(0,dur()-v),at-frac*v)); draw(); }
  C.body.querySelectorAll("[data-cz]").forEach(x=>x.classList.toggle("on",Math.abs(+x.dataset.cz-C.view)<1e-6));
}
function pick(i,center){
  if(!C||!C.d) return;
  C.sel=Math.max(0,Math.min(C.times.length-1,i));
  const [a,b]=T(C.sel);
  if(center||a<C.t0||b>C.t0+C.view) C.t0=Math.max(0,Math.min(Math.max(0,dur()-C.view),(a+b)/2-C.view/2));
  draw(); status();
}

function status(){
  const i=C.sel, [a,b]=T(i), w=C.d.words[i];
  $("#cpword").innerHTML=`<b>${esc(w)}</b> <span class="note" style="margin:0">word ${i+1} of ${C.times.length} &middot; ${f2(a)}&ndash;${f2(b)} s${C.guessed.has(i)&&!C.edits.has(i)?" &middot; <span style=\"color:var(--warn)\">placed by guess</span>":""}${C.edits.has(i)?" &middot; <span style=\"color:var(--ok)\">moved</span>":""}</span>`;
  const n=C.edits.size;
  $("#cpsave").disabled=!n; $("#cpdrop").disabled=!n;
  $("#cpsave").textContent=n?`Save ${n} word${n>1?"s":""}`:"Save";
}
function msg(t,html){ const m=$("#cpmsg"); if(m){ if(html) m.innerHTML=t; else m.textContent=t; } }

// ---- drawing: the strip (the words over the waveform, the picked one in the accent colour) and the whole-voice bar
const X=(t,w)=>(t-C.t0)/C.view*w;
function fit(cv){ const r=cv.getBoundingClientRect(), k=window.devicePixelRatio||1;
  if(cv.width!==Math.round(r.width*k)||cv.height!==Math.round(r.height*k)){cv.width=Math.round(r.width*k);cv.height=Math.round(r.height*k);}
  const g=cv.getContext("2d"); g.setTransform(k,0,0,k,0,0); return [g,r.width,r.height]; }
function draw(){
  const cv=$("#cpwave"); if(!cv||!C||!C.d) return;
  const [g,w,h]=fit(cv), lane=28, mid=lane+(h-lane)/2, amp=(h-lane)/2-4;
  const acc=css("--accent"), warn=css("--warn"), ok=css("--ok"), dim=css("--dim"), text=css("--text"), bd=css("--border2");
  g.clearRect(0,0,w,h);
  g.fillStyle=css("--sunk"); g.fillRect(0,0,w,h);
  const [sa,sb]=T(C.sel); g.fillStyle=css("--accent-soft"); g.fillRect(X(sa,w),lane,X(sb,w)-X(sa,w),h-lane);
  if(C.peaks){ g.fillStyle=dim; const P=C.peaks, close=C.buf&&C.view/w<.01;   // a 10 ms peak would be wider than a pixel
    const sr=close?C.buf.sampleRate:0;
    for(let x=0;x<w;x++){ let m=0;
      if(close){ const s0=Math.max(0,Math.floor((C.t0+x/w*C.view)*sr)), s1=Math.max(s0+1,Math.floor((C.t0+(x+1)/w*C.view)*sr));
        for(const d of P.ch) for(let s=s0;s<s1&&s<d.length;s++){ const v=Math.abs(d[s]); if(v>m) m=v; }
        m/=P.top; }
      else{ const k0=Math.floor((C.t0+x/w*C.view)*100), k1=Math.max(k0+1,Math.floor((C.t0+(x+1)/w*C.view)*100));
        for(let k=k0;k<k1&&k<P.length;k++) if(k>=0&&P[k]>m) m=P[k]; }
      const y=Math.max(.5,Math.min(1,m)*amp); g.fillRect(x,mid-y,1,y*2); } }
  g.strokeStyle=bd; g.beginPath(); g.moveTo(0,lane+.5); g.lineTo(w,lane+.5); g.stroke();
  g.font="12px "+css("--font"); g.textBaseline="middle";
  const step=C.view<=1.2?.1:C.view<=3.5?.5:1;            // a time mark every 0.1, 0.5 or 1 s, by the zoom
  for(let n=Math.ceil(C.t0/step-1e-6);n*step<=C.t0+C.view;n++){ const s=n*step, x=X(s,w), whole=Math.abs(s-Math.round(s))<1e-6;
    g.fillStyle=bd; g.fillRect(x,h-(whole?6:4),1,whole?6:4); g.fillStyle=dim; g.fillText((step<1?s.toFixed(1):s)+" s",x+3,h-9); }
  for(let i=0;i<C.times.length;i++){ const [a,b]=T(i); if(b<C.t0||a>C.t0+C.view) continue;
    const x0=X(a,w), x1=X(b,w), on=i===C.sel, gs=C.guessed.has(i)&&!C.edits.has(i), ed=C.edits.has(i);
    g.fillStyle=on?acc:ed?ok:css("--surface3"); g.globalAlpha=on?1:.9; g.fillRect(x0,3,Math.max(2,x1-x0),lane-6); g.globalAlpha=1;
    if(gs){ g.strokeStyle=warn; g.lineWidth=2; g.setLineDash([4,3]); g.strokeRect(x0+1,4,Math.max(2,x1-x0)-2,lane-8); g.setLineDash([]); g.lineWidth=1; }
    g.fillStyle=on?css("--accent-ink"):text; g.save(); g.beginPath(); g.rect(x0,0,Math.max(0,x1-x0),lane); g.clip();
    g.fillText(C.d.words[i],x0+4,lane/2); g.restore();
    g.fillStyle=on?acc:bd; g.fillRect(x0,lane,1,h-lane); }
  if(C.playing){ const x=X(C.playing.t(),w); g.fillStyle=css("--bad"); g.fillRect(x,0,2,h); }
  drawAll();
}
function drawAll(){
  const cv=$("#cpall"); if(!cv) return;
  const [g,w,h]=fit(cv), D=dur();
  g.clearRect(0,0,w,h); g.fillStyle=css("--sunk"); g.fillRect(0,0,w,h);
  if(C.peaks){ g.fillStyle=css("--faint"); const P=C.peaks, per=P.length/w;
    for(let x=0;x<w;x++){ let m=0; for(let k=Math.floor(x*per);k<Math.floor((x+1)*per);k++) if(P[k]>m) m=P[k]; const y=Math.max(.5,m*(h/2-2)); g.fillRect(x,h/2-y,1,y*2); } }
  g.fillStyle=css("--warn"); C.guessed.forEach(i=>{ if(!C.edits.has(i)) g.fillRect(T(i)[0]/D*w,0,2,4); });
  g.fillStyle=css("--ok"); C.edits.forEach((ab)=>g.fillRect(ab[0]/D*w,h-4,2,4));
  g.strokeStyle=css("--accent"); g.lineWidth=2; g.strokeRect(C.t0/D*w+1,1,Math.max(4,C.view/D*w-2),h-2); g.lineWidth=1;
}

// ---- listening: just the word, or from a second before it
function play(a,b){
  if(!C.buf||!C.ctx) return;
  stop(); if(C.ctx.state==="suspended") C.ctx.resume();
  const s=C.ctx.createBufferSource(); s.buffer=C.buf; s.connect(C.ctx.destination);
  a=Math.max(0,a); const len=Math.max(.05,b-a), t0=C.ctx.currentTime;
  s.start(0,a,len); C.src=s;
  C.playing={t:()=>Math.min(b,a+(C.ctx.currentTime-t0))};
  const tick=()=>{ if(!C||C.src!==s) return; draw(); if(C.ctx.currentTime-t0<len) requestAnimationFrame(tick); else {C.playing=null;draw();} };
  s.onended=()=>{ if(C&&C.src===s){C.src=null;C.playing=null;draw();} };
  requestAnimationFrame(tick);
}
function stop(){ if(C&&C.src){ try{C.src.stop()}catch(e){} C.src=null; C.playing=null; } }
const playWord=()=>{ const [a,b]=T(C.sel); play(a,b); };
const playAround=()=>{ const [a,b]=T(C.sel); play(a-1,b+.5); };

function wire(){
  const cv=$("#cpwave"), all=$("#cpall");
  $("#cpprev").onclick=()=>pick(C.sel-1); $("#cpnext").onclick=()=>pick(C.sel+1);
  if($("#cpguess")) $("#cpguess").onclick=nextGuessed;
  $("#cpplay").onclick=playWord; $("#cparound").onclick=playAround;
  C.body.querySelectorAll("[data-cz]").forEach(b=>b.onclick=()=>zoom(+b.dataset.cz));
  $("#cpdrop").onclick=()=>{ C.edits.clear(); draw(); status(); msg(""); };
  $("#cpsave").onclick=save;
  if($("#cpundo")) $("#cpundo").onclick=undoAll;
  // dragging on the strip: grab a word's edge (EDGE px) or its middle; a click on the waveform picks the word there
  let drag=null;
  const at=e=>{ const r=cv.getBoundingClientRect(); return {x:e.clientX-r.left,w:r.width,y:e.clientY-r.top}; };
  const hit=(x,w)=>{ const t=C.t0+x/w*C.view; let best=null;
    for(let i=0;i<C.times.length;i++){ const [a,b]=T(i), x0=X(a,w), x1=X(b,w);
      if(x>=x0-EDGE&&x<=x1+EDGE){ const how=Math.abs(x-x0)<=EDGE&&x1-x0>EDGE*2.5?"start":Math.abs(x-x1)<=EDGE&&x1-x0>EDGE*2.5?"end":x>=x0&&x<=x1?"all":null;
        if(how&&(!best||i===C.sel)) best={i,how}; } }
    return best||{i:null,t}; };
  const fingers=new Map(); let pinch=null;
  const spread=()=>{ const [a,b]=[...fingers.values()]; return {d:Math.max(10,Math.abs(a.x-b.x)),x:(a.x+b.x)/2}; };
  cv.onpointerdown=e=>{ const p=at(e);
    if(e.pointerType==="touch"){ fingers.set(e.pointerId,p);
      if(fingers.size===2){ if(drag){ setWord(drag.i,drag.orig[0],drag.orig[1]); drag=null; draw(); status(); }
        const s=spread(); pinch={d:s.d,view:C.view,at:C.t0+s.x/p.w*C.view,frac:s.x/p.w}; return; }
      if(fingers.size>2) return; }
    const h=hit(p.x,p.w); cv.focus();
    if(h.i==null){ let n=0; for(let i=0;i<C.times.length;i++) if(T(i)[0]<=h.t) n=i; pick(n); return; }
    if(h.i!==C.sel) pick(h.i);
    drag={i:h.i,how:h.how,x:p.x,w:p.w,orig:T(h.i).slice()}; try{cv.setPointerCapture(e.pointerId)}catch(x){} };
  cv.onpointermove=e=>{ const p=at(e);
    if(fingers.has(e.pointerId)) fingers.set(e.pointerId,p);
    if(pinch){ if(fingers.size===2){ const s=spread(); zoom(pinch.view*pinch.d/s.d,pinch.at,pinch.frac); } return; }
    if(!drag){ const h=hit(p.x,p.w); cv.style.cursor=h.how==="start"||h.how==="end"?"ew-resize":h.how==="all"?"grab":"default"; return; }
    const dt=(p.x-drag.x)/drag.w*C.view;
    setWord(drag.i,drag.orig[0],drag.orig[1]); move(drag.i,dt,drag.how); };
  cv.onpointerup=cv.onpointercancel=e=>{ fingers.delete(e.pointerId);
    if(pinch){ if(!fingers.size) pinch=null; return; }
    if(drag){ drag=null; playWord(); } };
  cv.addEventListener("wheel",e=>{                      // Ctrl+wheel / a trackpad pinch zooms where you point; Shift or sideways scrolls
    const p=at(e), sideways=Math.abs(e.deltaX)>Math.abs(e.deltaY);
    if(e.ctrlKey||e.metaKey){ e.preventDefault(); const f=Math.exp(Math.max(-1,Math.min(1,e.deltaY/(e.deltaMode?3:100)))*.35);
      zoom(C.view*f,C.t0+p.x/p.w*C.view,p.x/p.w); }
    else if(e.shiftKey||sideways){ e.preventDefault(); const dx=sideways?e.deltaX:e.deltaY;
      C.t0=Math.max(0,Math.min(Math.max(0,dur()-C.view),C.t0+dx/(e.deltaMode?.03:1)/p.w*C.view)); draw(); }
  },{passive:false});
  cv.onkeydown=e=>{
    const k=e.key, step=e.shiftKey?.01:.05;
    if(k==="ArrowLeft"||k==="ArrowRight"){ e.preventDefault(); move(C.sel,k==="ArrowLeft"?-step:step,e.ctrlKey||e.metaKey?"end":"all"); }
    else if(k==="["){ e.preventDefault(); pick(C.sel-1); }
    else if(k==="]"){ e.preventDefault(); pick(C.sel+1); }
    else if(k==="g"||k==="G"){ e.preventDefault(); nextGuessed(); }
    else if(k===" "){ e.preventDefault(); playWord(); }
    else if(k==="Enter"){ e.preventDefault(); playAround(); }
    else if(k==="+"||k==="="||k==="-"||k==="_"){ e.preventDefault(); const [a,b]=T(C.sel),m=(a+b)/2;   // zoom on the picked word
      zoom(C.view*(k==="-"||k==="_"?1.6:1/1.6),m,Math.max(0,Math.min(1,(m-C.t0)/C.view))); }
    else if(k==="Escape"&&C.src){ e.preventDefault(); stop(); draw(); }
  };
  let allDrag=false;
  const jump=e=>{ const r=all.getBoundingClientRect(), t=(e.clientX-r.left)/r.width*dur();
    C.t0=Math.max(0,Math.min(dur()-C.view,t-C.view/2)); draw(); };
  all.onpointerdown=e=>{ allDrag=true; try{all.setPointerCapture(e.pointerId)}catch(x){} jump(e); };
  all.onpointermove=e=>{ if(allDrag) jump(e); };
  all.onpointerup=all.onpointercancel=()=>{ allDrag=false; };
  if(!C.ro){ C.ro=new ResizeObserver(()=>draw()); C.ro.observe(cv); }
}
function nextGuessed(){
  const g=[...C.guessed].filter(i=>!C.edits.has(i)).sort((a,b)=>a-b); if(!g.length){ msg("Every guessed word has been moved."); return; }
  pick(g.find(i=>i>C.sel)??g[0],true);
}

async function post(url,body){
  const r=await fetch(url,{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)});
  return r.ok?r.json():{error:await r.text()};
}
async function save(){
  const changes=[...C.edits].map(([i,[a,b]])=>({i,start:a,end:b}));
  $("#cpsave").disabled=true; msg("Saving…");
  const r=await post("/api/captions/"+encodeURIComponent(C.name),{changes,mtime:C.d.mtime});
  if(r.error){ msg(r.error); status(); return; }
  const n=r.moved.length, g=r.unguessed.length;
  after(r,`Saved ${n} word${n===1?"":"s"}${!g?"":n===1?" (it was placed by guess)":` (${g} of them placed by guess)`}.`);
}
async function undoAll(){
  if(dirty()&&!confirm("Throw away the changes you haven't saved too?")) return;
  if(!confirm("Put back the times the voice aligner gave every word? Every caption fix on this voice is undone.")) return;
  const r=await post("/api/captions/"+encodeURIComponent(C.name)+"/undo",{});
  if(r.error){ msg(r.error); return; }
  after(r,"Put back: every word has the aligner's times again.");
}
function wirePost(){
  const b=$("#cppost"), pb=document.querySelector('[data-build="post"]');
  if(b) b.onclick=()=>{ if(pb) pb.click(); };
}
function after(r,text){
  stop();
  const html=r.post?`${esc(text)} The video still has the old caption times: <button class="sm ghost" id="cppost">${ic("music",13)} Captions &amp; mix again</button>`
    :r.post_before?esc(text+" That moved where a beat starts, so its drawn frames no longer fit: make a preview to see the new captions.")
    :esc(text+" The captions use the new times from the next preview or final.");
  said={name:C.name,html}; reopen={name:C.name,i:C.sel};
  if(redraw){ redraw(); return; }                     // the page draws itself again and the editor reopens here
  load(C.name,C.box);
}
