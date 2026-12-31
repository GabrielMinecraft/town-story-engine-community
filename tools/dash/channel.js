// The Channel page: YouTube Studio / TikTok Studio numbers per upload (tools/channel.py).

import {S, $, esc, ic, setNav, gameOn} from "./core.js";
import {renderList} from "./list.js";

// ------------------------------------------------ channel: numbers per upload and platform (tools/channel.py)
// /api/channel = every uploaded video with its length (timings.json), hook type, where it went and dated readings;
// the page compares big vs quiet openings and plots retention against length. Under 20 views, or mostly search
// views, a video is left out of both comparisons (tiny samples and accidental searchers say nothing about the
// script). every number belongs to one platform (settings.json "platforms"); posting to both shows a tab per
// platform and nothing is ever averaged across them. TikTok has no "stayed to watch": it gives average watch time
// (the server turns it into % viewed with the video's length) and "watched full video".
let chData=null, chOpen=null, chPlat=null;
const MINV=20, pct=x=>x==null?"-":(+x).toFixed(x%1?1:0)+"%";
const L=v=>(v.latest_by&&v.latest_by[chPlat])||{};
const chCounted=v=>(L(v).views??0)>=MINV&&L(v).source!=="search";
const isTT=()=>chPlat==="tiktok";
// the "hook" number: YouTube's stayed to watch; TikTok has none, so its watched-full % stands in on the second bar
function chHookBars(vs){
  const C={big:"var(--ok)",quiet:"var(--warn)"}, avg=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
  const bar=(label,key)=>{
    const rows=["big","quiet"].map(h=>{const a=vs.filter(v=>v.hook===h&&chCounted(v)&&L(v)[key]!=null).map(v=>+L(v)[key]); return [h,avg(a),a.length]});
    return `<p class="note" style="margin:12px 0 2px"><b>${label}</b></p>`+rows.map(([h,m,n])=>`<div class="hbar"><span>${h==="big"?"Big open":"Quiet open"}</span>
      <div class="tr"><i style="width:${m==null?0:Math.min(100,m)}%;background:${C[h]}"></i></div><span>${m==null?"<small>no data</small>":`<b>${m.toFixed(1)}%</b> <small>${n} video${n>1?"s":""}</small>`}</span></div>`).join("");
  };
  const unset=vs.filter(v=>!v.hook&&chCounted(v)).length;
  return (isTT()?bar("Average % viewed (the hold)","retention")+bar("Watched the full video","full")
      :bar("Stayed to watch (the hook)","stayed")+bar("Average % viewed (the hold)","retention"))
    +`<p class="note" style="margin:10px 0 0">${unset?`${unset} counted video${unset>1?"s have":" has"} no hook type yet: set it in the table below.`:"Every counted video has a hook type."}</p>`
    +chMedals();
}
// Hook mastery (Golden Lantern, progress.py hook_mastery): bronze for 3 videos out with the hook, silver when 3
// settled day-7 readings (100+ views) average at or above the channel, gold for 6 that are 5+ points above it.
// Only on the main platform's tab (that's what it's worked out from), and not with the game layer switched off.
function chMedals(){
  if(!chHooks||!gameOn()||chData&&chPlat!==chData.platforms[0]) return "";
  const next=x=>x.tier===0?`${Math.max(0,3-x.videos)} more video${3-x.videos===1?"":"s"} out with it for bronze`
    :x.tier===1?(x.readings<3?`${3-x.readings} more settled reading${3-x.readings===1?"":"s"} (100+ views) for silver`:`silver once its average reaches your channel's`)
    :x.tier===2?(x.readings<6?`${6-x.readings} more settled reading${6-x.readings===1?"":"s"} for gold`:`gold at 5 points above your channel`):"gold: the top";
  return `<div class="chmedals">${Object.values(chHooks).map(x=>`<div class="chmedal ${x.metal||"none"}" title="${esc(x.avg==null?`${x.videos} videos out`:`${x.videos} videos out, ${x.readings} settled readings averaging ${x.avg}% (your channel: ${x.channel}%)`)}">
      <span class="md" aria-hidden="true"></span><span><b>${x.hook==="big"?"Big open":x.hook==="quiet"?"Quiet open":esc(x.hook)}: ${x.metal?x.metal:"no medal yet"}</b>
      <small>${esc(next(x))}</small></span></div>`).join("")}</div>
    <p class="note" style="margin:4px 0 0">Hook mastery (Golden Lantern): the medals hang in the Studio's Growth room.</p>`;
}
function chScatter(vs){
  const pts=vs.filter(v=>chCounted(v)&&L(v).retention!=null&&v.seconds);
  if(pts.length<2) return `<p class="note">Needs average % viewed for at least two videos with ${MINV}+ views.</p>`;
  const W=640,H=300,Lm=44,R=16,T=14,B=34, xs=pts.map(v=>v.seconds), ys=pts.map(v=>+L(v).retention);
  const x0=Math.min(40,Math.floor(Math.min(...xs)/5)*5), x1=Math.max(70,Math.ceil(Math.max(...xs)/5)*5+5), y1=Math.max(100,Math.ceil(Math.max(...ys)/10)*10);
  const X=s=>Lm+(s-x0)/(x1-x0)*(W-Lm-R), Y=r=>T+(1-r/y1)*(H-T-B), C={big:"var(--ok)",quiet:"var(--warn)"};
  let g="";
  for(let r=0;r<=y1;r+=20) g+=`<line class="gl" x1="${Lm}" x2="${W-R}" y1="${Y(r)}" y2="${Y(r)}"/><text x="${Lm-6}" y="${Y(r)+4}" text-anchor="end">${r}%</text>`;
  for(let s=Math.ceil(x0/10)*10;s<=x1;s+=10) g+=`<text x="${X(s)}" y="${H-B+16}" text-anchor="middle">${s} s</text>`;
  g+=`<line class="ax" x1="${Lm}" x2="${W-R}" y1="${Y(0)}" y2="${Y(0)}"/><line class="lim" x1="${X(45)}" x2="${X(45)}" y1="${T}" y2="${Y(0)}"/>
    <text x="${X(45)+5}" y="${T+10}" style="fill:var(--warn)">45 s target</text><text x="${(Lm+W-R)/2}" y="${H-4}" text-anchor="middle">length</text>`;
  const placed=[];                                    // labels: nudge up/down until they don't overlap another one
  g+=pts.slice().sort((a,b)=>a.seconds-b.seconds).map(v=>{
    const cx=X(v.seconds), cy=Y(+L(v).retention), w=v.name.length*6.2, dx=placed.some(p=>Math.abs(p.cx-cx)<3&&Math.abs(p.cy-cy)<3)?5:0;  // same spot: show both dots
    let lx=cx+dx+9, ly=cy+4;
    for(const o of pts){const ox=X(o.seconds), oy=Y(+L(o).retention);      // a dot just to the right: start after it
      if(o!==v&&ox>=cx&&ox-cx<18&&Math.abs(oy-cy)<10) lx=Math.max(lx,ox+dx+14)}
    for(const off of [0,13,-13,26,-26,39,-39]){ly=cy+4+off;
      if(!placed.some(p=>lx<p.x+p.w&&p.x<lx+w&&Math.abs(p.y-ly)<12)) break}
    placed.push({x:lx,y:ly,w,cx,cy});
    return `<g><title>${esc(v.name)}: ${v.seconds} s, ${pct(L(v).retention)} average viewed, ${L(v).views} views</title>
    <circle cx="${cx+dx}" cy="${cy}" r="6" fill="${C[v.hook]||"var(--dim)"}" stroke="var(--surface)" stroke-width="1.5"/>
    <text x="${lx}" y="${ly}" style="fill:var(--text)">${esc(v.name)}</text></g>`}).join("");
  return `<svg class="chsvg" viewBox="0 0 ${W} ${H}" role="img" aria-label="average percent viewed against video length">${g}</svg>
    <p class="note" style="margin:6px 0 0"><span style="color:var(--ok)">&#9679;</span> big open &nbsp;<span style="color:var(--warn)">&#9679;</span> quiet open &nbsp;<span style="color:var(--dim)">&#9679;</span> not set</p>`;
}
// the mark after a video's name: a reading due now on this platform (red), or out but not settled yet (no day-7
// reading; records and hook averages leave it out until it is)
function chMark(v){
  const d=chDue.due[v.name+"|"+chPlat];
  if(d) return ` <span class="chdue" title="Due since ${esc(d.since)}. Type in what ${esc(chData.studio[chPlat])} shows today.">day ${d.day} due</span>`;
  if((chDue.unsettled[chPlat]||new Set()).has(v.name)) return ` <span class="chwait" title="No reading from day 7 on yet, so records and hook averages leave it out for now.">not settled yet</span>`;
  return "";
}
function chRow(v){
  const l=L(v), tt=isTT(), watch=l.watch!=null?(+l.watch).toFixed(1)+" s":l.retention!=null&&v.seconds?(l.retention/100*v.seconds).toFixed(1)+" s":"-";
  const why=(l.views??0)<MINV?`under ${MINV} views`:l.source==="search"?"mostly search views":"";
  const mine=v.readings.map((r,k)=>[r,k]).filter(([r])=>(r.platform||"youtube")===chPlat);   // k: the index in all of them
  const many=chData.platforms.length>1;
  return `<tr class="${why?"thin":""}" ${why?`title="Left out of the comparisons: ${why}"`:""}>
    <td><a href="#${esc(v.name)}">${esc(v.name)}</a>${chMark(v)}</td><td>${esc(v.date||"")}</td><td class="num">${v.seconds?v.seconds+" s":"-"}</td>
    <td><select data-hook="${esc(v.name)}">${chData.hooks.map(h=>`<option value="${h}" ${h===v.hook?"selected":""}>${h||"not set"}</option>`).join("")}</select></td>
    <td class="num">${l.views??"-"}</td><td class="num">${pct(tt?l.full:l.stayed)}</td><td class="num">${pct(l.retention)}</td><td class="num">${watch}</td>
    <td>${esc(l.source||"-")}</td><td>${esc(l.date||"")}</td>
    <td><button class="sm ghost" data-add="${esc(v.name)}">${ic("plus",12)} Numbers</button></td></tr>
    ${chOpen===v.name?`<tr><td colspan="11"><div class="chform">
      <label>Read on <input id="cdate" type="date" value="${new Date(Date.now()-new Date().getTimezoneOffset()*6e4).toISOString().slice(0,10)}"></label>
      <label>Views <input id="cviews" inputmode="numeric" placeholder="${l.views??""}"></label>
      ${tt?`<label title="TikTok Studio: average watch time. % viewed is worked out from the video's length${v.seconds?` (${v.seconds} s)`:""}.">Avg watch time (s) <input id="cwatch" inputmode="decimal" placeholder="${l.watch??""}"></label>
      <label>Watched full video % <input id="cfull" inputmode="decimal" placeholder="${l.full??""}"></label>`
      :`<label>Stayed % <input id="cstay" inputmode="decimal" placeholder="${l.stayed??""}"></label>
      <label>Avg % viewed <input id="cret" inputmode="decimal" placeholder="${l.retention??""}"></label>`}
      <label>Source <select id="csrc">${chData.sources_by[chPlat].map(s=>`<option value="${s}" ${s===l.source?"selected":""}>${s||"not recorded"}</option>`).join("")}</select></label>
      <label>Note <input id="cnote" class="wide" placeholder="optional, e.g. drops at 20 s"></label>
      <label><input id="cworks" type="checkbox" checked style="width:auto"> also add a line to what-works.md</label>
      <button id="csave" class="sm">Save</button><button id="ccancel" class="sm ghost">Cancel</button><span id="cmsg" class="note" role="status"></span></div>
      ${many?`<div class="chreads">Posted to: ${chData.platforms.map(p=>`<label style="display:inline;margin-right:8px"><input type="checkbox" data-pf="${p}" style="width:auto" ${v.platforms.includes(p)?"checked":""}> ${esc(chData.labels[p])}</label>`).join("")}
        <small class="note">${v.platforms_set?"Ticked by you.":"Worked out from its readings and your settings."} Numbers are only asked for where it went.</small></div>`:""}
      ${mine.length?`<div class="chreads">Earlier: ${mine.map(([r,k])=>`<span>${esc(r.date)}: ${[r.views!=null?r.views+" views":"",r.stayed!=null?pct(r.stayed)+" stayed":"",
        r.watch!=null?r.watch+" s watched":"",r.retention!=null?pct(r.retention)+" viewed":"",r.full!=null?pct(r.full)+" to the end":"",r.source||""].filter(Boolean).join(", ")}
        <a href="javascript:void 0" data-del="${k}" title="Delete this reading">${ic("x",12)}</a></span>`).join("")}</div>`:""}</td></tr>`:""}`;
}
async function chPost(body){
  let r; try{r=await (await fetch("/api/channel",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)})).json()}
  catch(e){r={error:"the dashboard server didn't answer"}}
  return r;
}
// which readings are due and which videos aren't settled (no reading from day 7 on), from progress.py, per
// platform. Asked again on every draw, so saving a reading clears its mark. A missing answer leaves the marks off.
let chDue={due:{},unsettled:{}}, chHooks=null;
async function chLoadDue(){
  const pg=await fetch("/api/progress-summary").then(r=>r.ok?r.json():null).catch(()=>null), rd=pg&&pg.readings;
  chHooks=pg&&pg.hooks||null;                        // hook mastery (#30): a medal per hook type
  if(!rd) return;
  const by=rd.unsettled_by||{youtube:rd.unsettled||[]};
  chDue={due:Object.fromEntries((rd.due||[]).map(d=>[d.name+"|"+(d.platform||"youtube"),d])),
    unsettled:Object.fromEntries(Object.entries(by).map(([p,a])=>[p,new Set(a)]))};
}
let chSeq=0;
async function showChannel(data,open,plat){
  S.current=null; setNav("channel"); renderList(false);
  const my=++chSeq;                                  // only the newest draw renders: a slow first load that finishes
  const [d]=await Promise.all([data||fetch("/api/channel").then(r=>r.json()),chLoadDue()]);   // after a tab click
  if(my!==chSeq) return;                             // must not switch the tab back
  data=chData=d;
  if(!location.hash.startsWith("#@channel")) return;
  // the tabs: the platforms you post to, plus any that already has readings (say after switching back to one)
  const tabs=data.all_platforms.filter(p=>data.platforms.includes(p)||data.videos.some(v=>v.readings.some(r=>(r.platform||"youtube")===p)));
  tabs.sort((a,b)=>(data.platforms.indexOf(a)+99)%99-(data.platforms.indexOf(b)+99)%99);
  if(plat&&tabs.includes(plat)) chPlat=plat;
  if(!chPlat||!tabs.includes(chPlat)) chPlat=data.platforms[0];
  if(open){chOpen=open; setTimeout(()=>{const f=$("#cviews"); if(f){f.closest("tr").previousElementSibling.scrollIntoView({block:"center"}); f.focus()}})}
  const tt=isTT(), studio=data.studio[chPlat];
  const vs=data.videos.filter(v=>v.platforms.includes(chPlat)||v.readings.some(r=>(r.platform||"youtube")===chPlat));
  const c=vs.filter(chCounted), sum=vs.reduce((a,v)=>a+(L(v).views||0),0);
  const best=k=>{const a=c.filter(v=>L(v)[k]!=null).sort((x,y)=>L(y)[k]-L(x)[k])[0]; return a?[pct(L(a)[k]),a.name]:["-",""]};
  const [bs,bsn]=best(tt?"full":"stayed"), [br,brn]=best("retention"), none=vs.filter(v=>!Object.keys(L(v)).some(k=>k!=="date"&&k!=="source"&&L(v)[k]!=null)).length;
  const due=Object.keys(chDue.due).filter(k=>k.endsWith("|"+chPlat)).length;
  const main=data.platforms[0], other=tabs.length>1;
  const sy=$("#main").scrollTop;
  $("#main").innerHTML=`<div class="page"><div class="phead"><div><h1>Channel</h1>
      <p class="sub">The numbers from ${esc(tabs.map(p=>data.studio[p]).join(" and "))} for each upload, and what they say about hooks and length. Type them in as they come.</p></div></div>
    ${other?`<div class="chtabs" role="tablist">${tabs.map(p=>{const n=Object.keys(chDue.due).filter(k=>k.endsWith("|"+p)).length;
      return `<button role="tab" aria-selected="${p===chPlat}" class="sm ${p===chPlat?"":"ghost"}" data-plat="${p}">${esc(data.labels[p])}${n?` <b style="color:var(--bad)">${n} due</b>`:""}</button>`}).join("")}
      <span class="note">${chPlat===main?"Records and hook averages use these numbers.":`Shown on their own: records use ${esc(data.labels[main])}.`}${data.platforms.includes(chPlat)?"":" You don't post here any more (Settings)."}</span></div>`:""}
    <div class="stats three">
      <div class="stat"><div class="k">${ic("film",14)} Uploads</div><div class="v">${vs.length}</div><div class="s">${none?`${none} with no numbers yet`:"all have numbers"}${due?` &middot; <b style="color:var(--bad)">${due} due</b>`:""}</div></div>
      <div class="stat"><div class="k">${ic("chart",14)} ${tt?"Best watched to the end":"Best stay rate"}</div><div class="v">${bs}</div><div class="s">${esc(bsn)}</div></div>
      <div class="stat"><div class="k">${ic("clock",14)} Best average viewed</div><div class="v">${br}</div><div class="s">${esc(brn)}</div></div></div>
    <div class="chgrid">
      <div class="hcard"><h2>${ic("bulb",18)} Big opening or quiet one?</h2><p class="note" style="margin:0">Averages over the ${c.length} videos with
        ${MINV}+ views on ${esc(data.labels[chPlat])} that weren't mostly found through search.</p>${chHookBars(vs)}</div>
      <div class="hcard"><h2>${ic("clock",18)} Is 45 s really the limit?</h2><p class="note" style="margin:0 0 8px">Average % viewed against length. Hover a dot for its numbers.</p>${chScatter(vs)}</div></div>
    <div class="hcard" style="margin-top:18px"><h2>${ic("list",18)} Every upload${other?` on ${esc(data.labels[chPlat])}`:""}</h2>
      <p class="note" style="margin:0 0 10px">Faded rows are left out of the comparisons (under ${MINV} views, or mostly search). ${sum.toLocaleString()} views in all.
        Type in what ${esc(studio)} shows. Saved in <code>${esc(data.file)}</code>.</p>
      <div class="mdt"><table class="ch"><tr><th>Video</th><th>Made</th><th>Length</th><th>Hook</th><th>Views</th><th>${tt?"Full video":"Stayed"}</th><th>Avg viewed</th><th>Avg watch</th><th>Source</th><th>Read on</th><th><span class="vh">actions</span></th></tr>
        ${vs.slice().reverse().map(chRow).join("")}</table></div></div></div>`;
  $("#main").scrollTop=sy;
  const redo=r=>{if(r.error){const m=$("#cmsg"); if(m) m.innerHTML=`<b style="color:var(--bad)">${esc(r.error)}</b>`; else alert(r.error); return false} showChannel(r); return true};
  $("#main").querySelectorAll("[data-plat]").forEach(b=>b.onclick=()=>{chPlat=b.dataset.plat; chOpen=null; showChannel(chData)});
  $("#main").querySelectorAll("[data-hook]").forEach(s=>s.onchange=async()=>redo(await chPost({action:"hook",name:s.dataset.hook,hook:s.value})));
  $("#main").querySelectorAll("[data-add]").forEach(b=>b.onclick=()=>{chOpen=chOpen===b.dataset.add?null:b.dataset.add; showChannel(chData); const f=$("#cviews"); if(f) f.focus()});
  $("#main").querySelectorAll("[data-pf]").forEach(cb=>cb.onchange=async()=>{
    const ps=[...document.querySelectorAll("[data-pf]")].filter(x=>x.checked).map(x=>x.dataset.pf);
    redo(await chPost({action:"platforms",name:chOpen,platforms:ps}))});
  const cc=$("#ccancel"); if(cc) cc.onclick=()=>{chOpen=null; showChannel(chData)};
  $("#main").querySelectorAll("[data-del]").forEach(a=>a.onclick=async()=>{
    if(!confirm("Delete this reading?")) return; redo(await chPost({action:"delete",name:chOpen,index:+a.dataset.del}))});
  const val=id=>{const e=$("#"+id); return e?e.value:""};
  const cs=$("#csave"); if(cs) cs.onclick=async()=>{cs.disabled=true;
    const r=await chPost({action:"add",name:chOpen,platform:chPlat,date:val("cdate"),views:val("cviews"),stayed:val("cstay"),retention:val("cret"),
      watch:val("cwatch"),full:val("cfull"),source:val("csrc"),note:val("cnote"),to_works:$("#cworks").checked});
    if(r.error){cs.disabled=false; redo(r); return} chOpen=null; showChannel(r)};
}

export {showChannel};
