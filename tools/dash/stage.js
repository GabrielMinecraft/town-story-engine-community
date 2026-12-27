/* The top-down stage editor: one beat of plan.json, seen from above and dragged into place.
 *
 * An ES module: video.js imports stageOpen() for the beat's Stage button. It reads and writes
 * /api/stage/<video>/<beat>, which only ever changes the numbers you can drag:
 * "place" [x, y, yaw], a move's "to" [x, y] and a shot's "az". Everything else in plan.json is left alone.
 *
 * World space is plan_story.py's: x to the right, y away from the camera, both in studs. An actor's forward for
 * yaw is (-sin yaw, cos yaw) and a shot's camera sits at (-sin az, cos az) from its subject (bounce/core/anim.py,
 * bounce/camera/shots.py), so yaw 0 and az 0 both point at the camera, up the screen here.
 */

import {esc} from "./core.js";

const STAGE_PAD = 26, STAGE_MIN = 14;          // px margin inside the canvas, and the smallest half-view in studs
const STAGE_COLS = ["#ffb627", "#7fd0ff", "#a9e58a", "#ff9a76", "#d8a7ff", "#ffb3c7", "#79d6d0", "#f3ede0"];

const STAGE_BODY = 0.9;      // studs: half the width of a person, for "you are standing in the bench"
const STAGE_LENS = 0.8;      // studs: a shot's ray stops short of its subject, as shot_check.py:421 does, because
                             // people legitimately stand in doorways, against walls and on seats
const STAGE_CAM_H = {chest:2.5, ground:0.6, shoulder:4.0};   // camera height in studs (bounce/camera/shots.py:58);
                             // "high" and "top" look down from above and are not blocked by the dressing

function stageForward(deg){const a=deg*Math.PI/180; return [-Math.sin(a), Math.cos(a)];}
function stageAngle(dx,dy){return Math.round(Math.atan2(-dx,dy)*180/Math.PI*10)/10;}   // inverse of stageForward

/* Distance from a point to a segment, in world studs. */
function stageSegDist(px,py,x0,y0,x1,y1){
  const dx=x1-x0, dy=y1-y0, L=dx*dx+dy*dy;
  const t=L?Math.max(0,Math.min(1,((px-x0)*dx+(py-y0)*dy)/L)):0;
  return Math.hypot(px-(x0+t*dx), py-(y0+t*dy));
}
/* How far apart segments a-b and p-q are, in studs; 0 when they cross.
 *
 * Deliberately a distance and not a yes/no "do these cross": set walls are axis-aligned and rounded to a quarter
 * stud, so a sight line very often runs exactly along one, and a camera placed with sin/cos lands a few 1e-16 off
 * the grid. Tests that ask whether a turn is exactly zero answer "not collinear" to that dust and miss a wall the
 * lens is pointing straight down. Comparing a distance to a tolerance cannot be fooled that way.
 */
function stageSegGap(ax,ay,bx,by,px,py,qx,qy){
  const d=(x1,y1,x2,y2,x3,y3)=>(x2-x1)*(y3-y1)-(y2-y1)*(x3-x1);
  const d1=d(px,py,qx,qy,ax,ay), d2=d(px,py,qx,qy,bx,by);
  const d3=d(ax,ay,bx,by,px,py), d4=d(ax,ay,bx,by,qx,qy);
  if(((d1>0&&d2<0)||(d1<0&&d2>0))&&((d3>0&&d4<0)||(d3<0&&d4>0))) return 0;   // a clean crossing
  return Math.min(stageSegDist(ax,ay,px,py,qx,qy), stageSegDist(bx,by,px,py,qx,qy),
                  stageSegDist(px,py,ax,ay,bx,by), stageSegDist(qx,qy,ax,ay,bx,by));
}
const STAGE_TOUCH = 0.05;     // studs: closer than this and a sight line is going through the piece, not past it

async function stageOpen(host,name,beat){
  if(!host) return;
  host.innerHTML=`<p class="note" style="margin:0">Reading the staging...</p>`;
  let S=null;
  try{
    const r=await fetch(`/api/stage/${encodeURIComponent(name)}/${beat}`);
    S=await r.json();
  }catch(e){ S={error:"the server did not answer"}; }
  if(S.error){host.innerHTML=`<p class="note" style="margin:0">Can't stage this beat: ${esc(S.error)}</p>`; return;}
  let G=null;                                    // the set's floor plan, or a reason there isn't one yet
  try{ G=await (await fetch(`/api/setgeo/${encodeURIComponent(S.set)}`)).json(); }
  catch(e){ G={measured:false,why:"the server did not answer",can_build:false}; }
  if(!Object.keys(S.place).length&&!S.moves.length&&!S.shots.length){
    host.innerHTML=`<p class="note" style="margin:0">Nothing to drag in this beat yet: it has no <code>place</code>,
      no move with a <code>to</code> and no <code>shots</code> with an <code>az</code>.</p>`;
    return;
  }
  host.innerHTML=`<div class="stage">
    <div class="stage-bar">
      <span class="stage-set">${esc(S.set)}</span>
      <button class="sm ghost" id="sgFitAct" title="Zoom to the people and cameras in this beat">Fit the beat</button>
      <button class="sm ghost" id="sgFitSet" title="Zoom out to the whole set">Fit the set</button>
      <span class="grow"></span>
      <span class="stage-msg" id="sgMsg" role="status"></span>
      <button class="sm ghost" id="sgUndo" hidden>Undo last save</button>
      <button class="sm ghost" id="sgReset" disabled>Undo changes</button>
      <button class="sm" id="sgSave" disabled>Save staging</button>
    </div>
    <canvas id="sgCv" width="760" height="560" tabindex="0"
      aria-label="Top-down plan of this beat. Drag someone to move them, drag the dot at their nose to turn them, drag a move's square to change where it goes, and drag a camera to change the angle it shoots from."></canvas>
    <ul class="stage-warn" id="sgWarn" hidden></ul>
    <div class="stage-legend">
      <span><i class="sg-k person"></i> drag to move &middot; drag the nose dot to turn</span>
      <span><i class="sg-k move"></i> where a walk or run ends</span>
      <span><i class="sg-k cam"></i> drag round the subject to change the angle</span>
      <span class="grow"></span><span id="sgReadout" class="sg-read"></span>
    </div>
    <p class="stage-geo" id="sgGeo"></p></div>`;
  const cv=host.querySelector("#sgCv"), g=cv.getContext("2d");
  const msg=host.querySelector("#sgMsg"), readout=host.querySelector("#sgReadout");
  const saveBtn=host.querySelector("#sgSave"), resetBtn=host.querySelector("#sgReset");
  const undoBtn=host.querySelector("#sgUndo");
  const warnBox=host.querySelector("#sgWarn"), geoBox=host.querySelector("#sgGeo");
  let base=JSON.stringify(S);                    // what's on disk: edits are the difference from this
  const colour={}; Object.keys(S.cast||{}).concat(Object.keys(S.place)).forEach(w=>{
    if(!(w in colour)) colour[w]=STAGE_COLS[Object.keys(colour).length%STAGE_COLS.length];});

  // ---- world <-> screen
  let view={s:1,ox:0,oy:0};
  /* Fit the action, or the whole set. A set is much bigger than a beat - school_front's dressing starts about 26
     studs out from where people stand - so fitting the action shows an empty field, and fitting the set makes the
     actors specks. Both are useful, and the wheel and a drag on empty floor cover everything in between. */
  function fit(what){
    const box=[Infinity,Infinity,-Infinity,-Infinity];
    const add=(x,y)=>{box[0]=Math.min(box[0],x);box[1]=Math.min(box[1],y);
                      box[2]=Math.max(box[2],x);box[3]=Math.max(box[3],y);};
    if(what==="set"&&G&&G.measured&&G.bounds){ add(G.bounds[0],G.bounds[1]); add(G.bounds[2],G.bounds[3]); }
    Object.values(S.place).forEach(p=>add(p[0],p[1]));
    S.moves.forEach(m=>add(m.to[0],m.to[1]));
    S.shots.forEach(sh=>{const t=S.place[sh.on]||[0,0], f=stageForward(sh.az);
      add(t[0]+f[0]*camR(), t[1]+f[1]*camR());});
    if(!isFinite(box[0])) { box[0]=box[1]=-STAGE_MIN; box[2]=box[3]=STAGE_MIN; }
    const cx=(box[0]+box[2])/2, cy=(box[1]+box[3])/2;
    const hw=Math.max(STAGE_MIN,(box[2]-box[0])/2+2), hh=Math.max(STAGE_MIN,(box[3]-box[1])/2+2);
    const s=Math.min((cv.width/2-STAGE_PAD)/hw,(cv.height/2-STAGE_PAD)/hh);
    view={s, ox:cv.width/2-cx*s, oy:cv.height/2+cy*s};
  }
  function zoomAt(px,py,factor){
    const s=Math.max(1.2,Math.min(90,view.s*factor));         // 1.2 px/stud shows a whole set; 90 is ~a hand span
    const k=s/view.s;
    view={s, ox:px-(px-view.ox)*k, oy:py-(py-view.oy)*k};
  }
  const camR=()=>Math.max(6,STAGE_MIN*0.55);                   // studs: how far out a camera marker is drawn
  const sx=x=>view.ox+x*view.s, sy=y=>view.oy-y*view.s;
  const wx=px=>(px-view.ox)/view.s, wy=py=>(view.oy-py)/view.s;

  // ---- what can be grabbed
  function handles(){
    const h=[];
    for(const [who,p] of Object.entries(S.place)){
      h.push({kind:"place",who,x:sx(p[0]),y:sy(p[1]),r:13});
      const f=stageForward(p[2]);
      h.push({kind:"yaw",who,x:sx(p[0])+f[0]*26,y:sy(p[1])-f[1]*26,r:8});
    }
    S.moves.forEach(m=>h.push({kind:"to",i:m.i,x:sx(m.to[0]),y:sy(m.to[1]),r:11}));
    S.shots.forEach(s2=>{
      const t=S.place[s2.on]||[0,0], f=stageForward(s2.az);
      h.push({kind:"az",i:s2.i,x:sx(t[0]+f[0]*camR()),y:sy(t[1]+f[1]*camR()),r:12});
    });
    return h;
  }
  function pick(px,py){
    let best=null,bd=1e9;
    for(const h of handles()){const d=Math.hypot(h.x-px,h.y-py); if(d<=h.r&&d<bd){bd=d;best=h;}}
    return best;
  }

  // ---- drawing
  function gridStep(){
    for(const n of [1,5,10,25,50,100]) if(n*view.s>=18) return n;   // keep squares readable at any zoom
    return 200;
  }
  function grid(){
    g.fillStyle="#0f1218"; g.fillRect(0,0,cv.width,cv.height);
    const n=gridStep(), step=n*view.s;
    g.lineWidth=1;
    const k0=Math.floor((0-view.ox)/step), k1=Math.ceil((cv.width-view.ox)/step);
    for(let k=k0;k<=k1;k++){
      g.strokeStyle=k?"rgba(255,255,255,.045)":"rgba(255,255,255,.14)";
      const x=Math.round(view.ox+k*step)+.5;
      g.beginPath(); g.moveTo(x,0); g.lineTo(x,cv.height); g.stroke();
    }
    const j0=Math.floor((0-view.oy)/step), j1=Math.ceil((cv.height-view.oy)/step);
    for(let j=j0;j<=j1;j++){
      g.strokeStyle=j?"rgba(255,255,255,.045)":"rgba(255,255,255,.14)";
      const y=Math.round(view.oy+j*step)+.5;
      g.beginPath(); g.moveTo(0,y); g.lineTo(cv.width,y); g.stroke();
    }
    g.fillStyle="#676e82"; g.font='11px ui-monospace,Consolas,monospace'; g.textBaseline="top";
    g.fillText("+y (toward the camera)",8,8);
    g.fillText((n===1?"1 stud":n+" studs")+" per square · wheel to zoom, drag the floor to pan",8,cv.height-18);
  }
  function person(who,p,hot){
    const X=sx(p[0]),Y=sy(p[1]),f=stageForward(p[2]);
    const c=bad.who.has(who)?"#ff6b6b":(colour[who]||"#ffb627");     // red = standing in the set
    g.beginPath(); g.moveTo(X,Y);
    const a=Math.atan2(-f[1],f[0]);
    g.arc(X,Y,22,a-0.5,a+0.5); g.closePath();
    g.fillStyle=c+"33"; g.fill();                                  // the wedge they face
    g.beginPath(); g.arc(X,Y,hot==="place"?12:10,0,7); g.fillStyle=c; g.fill();
    g.strokeStyle="#0f1218"; g.lineWidth=2; g.stroke();
    g.beginPath(); g.arc(X+f[0]*26,Y-f[1]*26,hot==="yaw"?7:5,0,7);  // the nose dot = turn handle
    g.fillStyle="#0f1218"; g.fill(); g.strokeStyle=c; g.lineWidth=2; g.stroke();
    g.fillStyle="#e9ebf2"; g.font='600 12px "Segoe UI",system-ui,sans-serif'; g.textAlign="center"; g.textBaseline="bottom";
    g.fillText(who,X,Y-15); g.textAlign="left";
  }
  function move(m,hot){
    const from=S.place[m.who]||[0,0], c=colour[m.who]||"#9aa1b4";
    const X=sx(m.to[0]),Y=sy(m.to[1]);
    g.save(); g.setLineDash([5,4]); g.strokeStyle=c+"aa"; g.lineWidth=2;
    g.beginPath(); g.moveTo(sx(from[0]),sy(from[1])); g.lineTo(X,Y); g.stroke(); g.restore();
    const r=hot?9:7;
    g.fillStyle="#0f1218"; g.fillRect(X-r,Y-r,r*2,r*2);
    g.strokeStyle=c; g.lineWidth=2; g.strokeRect(X-r,Y-r,r*2,r*2);
    g.fillStyle=c; g.font='11px ui-monospace,Consolas,monospace'; g.textBaseline="top"; g.textAlign="center";
    g.fillText(m.do||"to",X,Y+r+3); g.textAlign="left";
  }
  function camera(s2,hot){
    const t=S.place[s2.on]||[0,0], f=stageForward(s2.az);
    const X=sx(t[0]+f[0]*camR()),Y=sy(t[1]+f[1]*camR());
    g.save(); g.setLineDash([3,4]); g.strokeStyle="rgba(255,182,39,.45)"; g.lineWidth=1;
    g.beginPath(); g.moveTo(X,Y); g.lineTo(sx(t[0]),sy(t[1])); g.stroke(); g.restore();
    const a=Math.atan2(sy(t[1])-Y,sx(t[0])-X);                     // pointing back at the subject
    g.save(); g.translate(X,Y); g.rotate(a);
    g.fillStyle=bad.shot.has(s2.i)?"#ff6b6b":(hot?"#ffc857":"#ffb627");   // red = it cannot see its subject
    g.beginPath(); g.moveTo(10,0); g.lineTo(-7,-7); g.lineTo(-7,7); g.closePath(); g.fill();
    g.strokeStyle="#0f1218"; g.lineWidth=1.5; g.stroke();
    g.restore();
    g.fillStyle="#ffb627"; g.font='11px ui-monospace,Consolas,monospace'; g.textBaseline="bottom"; g.textAlign="center";
    g.fillText(`${Math.round(s2.az)}°`,X,Y-11); g.textAlign="left";
  }
  // ---- the set's dressing, as horizontal sections through the measured triangles (tools/stage_geo.py)
  function setPlan(){
    if(!G||!G.measured) return;
    for(const pc of G.pieces){
      for(const [x0,y0,x1,y1,z] of pc.segs){
        // taller sections are drawn stronger, so a wall reads as a wall and a bench seat as a bench seat
        const a=0.22+0.5*(z-G.slices[0])/Math.max(0.001,G.slices[G.slices.length-1]-G.slices[0]);
        g.strokeStyle=pc.cut?`rgba(120,140,170,${a*0.55})`:`rgba(150,170,200,${a})`;
        g.lineWidth=pc.cut?1:1.6;
        g.save(); if(pc.cut) g.setLineDash([4,3]);
        g.beginPath(); g.moveTo(sx(x0),sy(y0)); g.lineTo(sx(x1),sy(y1)); g.stroke(); g.restore();
      }
    }
  }
  /* What the set says is wrong with this blocking. Both tests run against exactly the sections drawn above, so a
     warning always matches the picture; neither is a substitute for `check`, which works in real 3D. */
  function problems(){
    const out=[];
    if(!G||!G.measured) return out;
    const all=[], tall=[];                           // tall = can block a lens; cutaways are hidden by the renderer
    for(const pc of G.pieces) for(const s of pc.segs){
      all.push([s,pc]); if(!pc.cut) tall.push([s,pc]);
    }
    for(const [who,p] of Object.entries(S.place)){
      let near=null,nd=1e9;
      for(const [s,pc] of all){
        const d=stageSegDist(p[0],p[1],s[0],s[1],s[2],s[3]);
        if(d<nd){nd=d;near=pc;}
      }
      if(near&&nd<STAGE_BODY) out.push({who,text:`${who} is standing in the set's ${near.name}`});
    }
    for(const s2 of S.shots){
      const t=S.place[s2.on]; if(!t) continue;
      const h=STAGE_CAM_H[s2.height]; if(h===undefined) continue;      // high / top / a number: looking down
      const f=stageForward(s2.az), cx=t[0]+f[0]*camR(), cy=t[1]+f[1]*camR();
      const L=Math.hypot(cx-t[0],cy-t[1]);
      const ex=cx+(t[0]-cx)/L*(L-STAGE_LENS), ey=cy+(t[1]-cy)/L*(L-STAGE_LENS);
      let hit=null;
      for(const [s,pc] of tall){
        if(s[4]<h-0.5) continue;                                      // lower than the lens: it shoots over the top
        if(stageSegDist(cx,cy,s[0],s[1],s[2],s[3])<0.6){hit={pc,inside:true};break;}
        if(stageSegGap(cx,cy,ex,ey,s[0],s[1],s[2],s[3])<=STAGE_TOUCH){hit={pc,inside:false};break;}
      }
      if(hit) out.push({shot:s2.i, text:hit.inside
        ? `the ${Math.round(s2.az)}° camera is in or right against the set's ${hit.pc.name}`
        : `the set's ${hit.pc.name} is between the ${Math.round(s2.az)}° lens and ${s2.on}`});
    }
    return out;
  }
  let bad={who:new Set(),shot:new Set()};
  function warn(){
    const list=problems();
    bad={who:new Set(list.filter(p=>p.who).map(p=>p.who)), shot:new Set(list.filter(p=>"shot" in p).map(p=>p.shot))};
    warnBox.hidden=!list.length;
    warnBox.innerHTML=list.map(p=>`<li>${esc(p.text)}</li>`).join("");
  }
  let hot=null;
  function draw(){
    warn();
    grid();
    setPlan();
    S.moves.forEach(m=>move(m,hot&&hot.kind==="to"&&hot.i===m.i));
    S.shots.forEach(s2=>camera(s2,hot&&hot.kind==="az"&&hot.i===s2.i));
    for(const [who,p] of Object.entries(S.place))
      person(who,p,hot&&hot.who===who?hot.kind:null);
  }

  // ---- dragging
  let drag=null;
  const at=e=>{const b=cv.getBoundingClientRect();
    return [(e.clientX-b.left)/(b.width||1)*cv.width,(e.clientY-b.top)/(b.height||1)*cv.height];};
  function dirty(quiet){
    const changed=JSON.stringify(S)!==base;
    saveBtn.disabled=!changed; resetBtn.disabled=!changed;
    if(changed) msg.textContent="unsaved changes";
    else if(!quiet) msg.textContent="";
  }
  function say(h){
    if(!h){readout.textContent="";return;}
    if(h.kind==="place"||h.kind==="yaw"){const p=S.place[h.who];
      readout.textContent=`${h.who}: x ${p[0].toFixed(1)}, y ${p[1].toFixed(1)}, facing ${Math.round(p[2])}°`;}
    else if(h.kind==="to"){const m=S.moves.find(m=>m.i===h.i);
      readout.textContent=`${m.who} ${m.do} to x ${m.to[0].toFixed(1)}, y ${m.to[1].toFixed(1)}`;}
    else{const s2=S.shots.find(s=>s.i===h.i);
      readout.textContent=`shot on ${s2.on||"the action"}: ${Math.round(s2.az)}°`;}
  }
  let pan=null;
  cv.addEventListener("wheel",e=>{
    e.preventDefault();
    const [px,py]=at(e);
    zoomAt(px,py,Math.pow(0.9,Math.sign(e.deltaY)));
    draw();
  },{passive:false});
  cv.addEventListener("pointerdown",e=>{
    const [px,py]=at(e), h=pick(px,py);
    e.preventDefault(); cv.setPointerCapture(e.pointerId);
    if(!h){ pan={px,py,ox:view.ox,oy:view.oy}; cv.style.cursor="grabbing"; return; }
    drag=h; hot=h; say(h); draw();
  });
  cv.addEventListener("pointermove",e=>{
    const [px,py]=at(e);
    if(pan){ view.ox=pan.ox+(px-pan.px); view.oy=pan.oy+(py-pan.py); draw(); return; }
    if(!drag){const h=pick(px,py); cv.style.cursor=h?"grab":"default";
      if((h&&h.kind)!==(hot&&hot.kind)||(h&&h.who)!==(hot&&hot.who)||(h&&h.i)!==(hot&&hot.i)){hot=h;say(h);draw();}
      return;}
    cv.style.cursor="grabbing";
    if(drag.kind==="place"){const p=S.place[drag.who];
      p[0]=Math.round(wx(px)*4)/4; p[1]=Math.round(wy(py)*4)/4;}
    else if(drag.kind==="yaw"){const p=S.place[drag.who];
      p[2]=stageAngle(wx(px)-p[0],wy(py)-p[1]);}
    else if(drag.kind==="to"){const m=S.moves.find(m=>m.i===drag.i);
      m.to[0]=Math.round(wx(px)*4)/4; m.to[1]=Math.round(wy(py)*4)/4;}
    else if(drag.kind==="az"){const s2=S.shots.find(s=>s.i===drag.i), t=S.place[s2.on]||[0,0];
      s2.az=stageAngle(wx(px)-t[0],wy(py)-t[1]);}
    say(drag); dirty(); draw();
  });
  const stop=e=>{if(drag||pan){cv.releasePointerCapture?.(e.pointerId);}
    drag=null; pan=null; cv.style.cursor="default"; draw();};
  cv.addEventListener("pointerup",stop); cv.addEventListener("pointercancel",stop);

  // ---- save / undo
  function edits(){
    const was=JSON.parse(base), out=[];
    for(const [who,p] of Object.entries(S.place)){
      const b=was.place[who];
      if(b[0]!==p[0]||b[1]!==p[1]||b[2]!==p[2]) out.push({kind:"place",who,x:p[0],y:p[1],yaw:p[2]});
    }
    S.moves.forEach(m=>{const b=was.moves.find(x=>x.i===m.i);
      if(b&&(b.to[0]!==m.to[0]||b.to[1]!==m.to[1])) out.push({kind:"to",i:m.i,x:m.to[0],y:m.to[1]});});
    S.shots.forEach(s2=>{const b=was.shots.find(x=>x.i===s2.i);
      if(b&&b.az!==s2.az) out.push({kind:"az",i:s2.i,az:s2.az});});
    return out;
  }
  resetBtn.onclick=()=>{S=JSON.parse(base); dirty(); draw();};   // the view stays where you put it
  saveBtn.onclick=async()=>{
    const list=edits();
    if(!list.length) return;
    saveBtn.disabled=true; msg.textContent="saving...";
    let res=null,err="";
    try{
      const r=await fetch(`/api/stage/${encodeURIComponent(name)}/${beat}`,
        {method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify({edits:list})});
      if(!r.ok) err=(await r.text())||("the server said "+r.status); else res=await r.json();
    }catch(e){ err="the server did not answer"; }
    if(err||(res&&res.error)){msg.textContent="could not save: "+(err||res.error); saveBtn.disabled=false; return;}
    S=res; base=JSON.stringify(S);                   // what the server wrote is now what's on screen
    dirty(true); draw(); undoShow();
    msg.innerHTML=`saved to plan.json &middot; run <b>check</b>, then redo this beat to see it`;
  };
  // "Undo last save": the server keeps the last 3 stage-editor saves (plan.json.bak1..3) and refuses when plan.json
  // changed since, so a later punchup or hand edit is never thrown away. S.undo says what it would undo.
  function undoShow(){
    const u=S.undo;
    undoBtn.hidden=!u;
    if(u) undoBtn.title=`Put plan.json back as it was before the save at ${u.at||"?"}`+
      (u.what==="settings"?" (that save was the Video settings)":u.beat!==beat?` (that save changed beat ${u.beat})`:"")+` · ${u.left} save${u.left===1?"":"s"} can be undone`;
  }
  undoShow();
  undoBtn.onclick=async()=>{
    if(JSON.stringify(S)!==base&&!confirm("Undo the last save? Your unsaved changes here are lost too.")) return;
    undoBtn.disabled=true; msg.textContent="undoing...";
    let res=null,err="";
    try{
      const r=await fetch(`/api/stage/${encodeURIComponent(name)}/${beat}/undo`,
        {method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:"{}"});
      if(!r.ok) err=(await r.text())||("the server said "+r.status); else res=await r.json();
    }catch(e){ err="the server did not answer"; }
    undoBtn.disabled=false;
    if(err||(res&&res.error)){msg.textContent="could not undo: "+(err||res.error); return;}
    S=res.stage; base=JSON.stringify(S);
    dirty(true); draw(); undoShow();
    msg.innerHTML=res.undone_what==="settings"?`undid the last save, which was the Video settings &middot; plan.json is back as it was`
      :res.undone_beat===beat?`undid the last save &middot; plan.json is back as it was`
      :`undid the last save, which changed beat ${res.undone_beat} &middot; open that beat to see it`;
  };
  // ---- the set under the grid: measured, measurable, or not available
  function geoNote(){
    if(G&&G.measured){
      geoBox.innerHTML=`The set is cut through at ${G.slices[0]}&ndash;${G.slices[G.slices.length-1]} studs up, so you
        see what someone can walk into. Dashed pieces are walls the renderer hides when the camera is outside them.
        ${G.truncated?"<b>Only part of the dressing is drawn: this set is unusually busy.</b>":""}`;
      return;
    }
    geoBox.innerHTML=`<span>No set under the grid: ${esc((G&&G.why)||"not measured")}.</span>`;
    if(G&&G.can_build){
      const b=document.createElement("button");
      b.className="sm ghost"; b.textContent="Measure this set";
      b.title="Runs Blender once to measure the set's dressing (~10-30 s), then the plan shows benches and walls";
      b.onclick=async()=>{
        b.disabled=true; b.textContent="Measuring the set...";
        try{ G=await (await fetch(`/api/setgeo/${encodeURIComponent(S.set)}`,
          {method:"POST",headers:{"X-Dashboard":"1"}})).json(); }
        catch(e){ G={measured:false,why:"the server did not answer",can_build:false}; }
        host.querySelector("#sgFitSet").disabled=!(G&&G.measured&&G.bounds);
        geoNote(); draw();
      };
      geoBox.append(" ",b);
    }
  }
  host.querySelector("#sgFitAct").onclick=()=>{fit(); draw();};
  const fitSet=host.querySelector("#sgFitSet");
  fitSet.onclick=()=>{fit("set"); draw();};
  fitSet.disabled=!(G&&G.measured&&G.bounds);
  geoNote(); fit(); draw();
}

export {stageOpen};
