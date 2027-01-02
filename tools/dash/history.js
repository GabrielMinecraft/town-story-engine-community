// The History page: every video, its size on disk, and the clean-up buttons.

import {S, $, esc, ic, gb, setNav} from "./core.js";
import {splitTitle, posterHtml, loadList} from "./list.js";
import {binHtml, wireBin} from "./manage.js";

// ------------------------------------------------ history
async function showHistory(){
  S.current=null; setNav("history"); loadList();
  const head=`<div class="phead"><div><h1>History</h1><p class="sub">Every video, newest first, with its numbers and the disk space it
    uses.</p></div></div>`;
  $("#main").innerHTML=`<div class="page">${head}<p class="note">Adding up the folder sizes takes a few seconds...</p></div>`;
  const rows=await (await fetch("/api/history")).json();
  if(location.hash!=="#@history") return;                     // moved on while loading
  const tot=rows.reduce((a,r)=>a+(r.size||0),0), left=rows.reduce((a,r)=>a+(r.leftovers||0),0);
  const byName=Object.fromEntries(S.VIDS.map(v=>[v.name,v]));
  $("#main").innerHTML=`<div class="page">${head}
    <div class="stats three">
      <div class="stat"><div class="k">${ic("film",14)} Videos</div><div class="v">${rows.length}</div><div class="s">${rows.filter(r=>/uploaded/i.test(r.status)).length} uploaded</div></div>
      <div class="stat"><div class="k">${ic("box",14)} On disk</div><div class="v">${gb(tot)}</div><div class="s">all the video folders together</div></div>
      <div class="stat ${left?"hot":""}"><div class="k">${ic("trash",14)} Render leftovers</div><div class="v">${gb(left)}</div>
        <div class="s">${left?`<button id="cleanall" class="sm" style="margin-top:4px">Clean up all</button>`:"nothing to clean up"}</div></div></div>
    <div id="cleanmsg" class="note" role="status"></div>
    <div id="hbinw"></div>
    <details class="hwhy"><summary>What does <b>Clean up</b> delete?</summary><p class="note">Render leftovers: every frame as a full-size
      picture, twice, plus temporary audio. It keeps <code>out.mp4</code>, the script, plan, voice, timings, storyboard sheets and your
      notes, so you can still watch the video, review it and render it again. After a clean-up, a sound-only remix (<code>post</code>)
      needs a new preview or final first.</p></details>
    <div class="tbar"><div class="seg" id="hseg">${[["","All",rows.length],["up","Uploaded",rows.filter(r=>/uploaded/i.test(r.status)).length],
        ["left","With leftovers",rows.filter(r=>r.leftovers).length]].map(([k,l,n])=>`<a href="#" data-hf="${k}" class="${k?"":"on"}">${l} <span class="n">${n}</span></a>`).join("")}</div>
      <span class="grow"></span>
      <div class="isearch">${ic("search",15)}<input type="search" id="hq" placeholder="Search title, rule, status..." spellcheck="false"></div></div>
    <div class="mdt hwrap"><table class="hist"><thead><tr><th><span class="vh">poster</span></th><th>video</th><th>date</th><th>status</th><th>score</th><th class="c-x">length</th><th class="c-x">words</th><th class="c-x">pace</th><th>size</th><th>leftovers</th><th><span class="vh">clean up</span></th></tr></thead>
    <tbody>${rows.map(r=>{const v=byName[r.name], [tt,hk]=splitTitle(r.title), up=/uploaded/i.test(r.status);
      return `<tr data-q="${esc((r.name+" "+r.title+" "+r.status).toLowerCase())}" data-up="${up?1:0}" data-left="${r.leftovers?1:0}">
      <td class="hp">${v?`<a href="#${esc(r.name)}" tabindex="-1" aria-hidden="true">${posterHtml(v)}</a>`:""}</td>
      <td class="hv2">${r.on_disk?`<a href="#${esc(r.name)}"><b>${esc(tt||r.name)}</b></a>`:`<b>${esc(tt||r.name)}</b>`}${r.rendering?` <span class="tag rend">rendering</span>`:""}
        ${tt?`<code class="folder">${esc(r.name)}</code>`:""}<small>${esc(hk)}</small></td>
      <td class="nw c-date">${esc(r.date)}</td>
      <td class="c-st">${up?`<span class="tag okt" style="margin:0" title="${esc(r.status)}">${ic("check",12)} uploaded</span>`:r.status?`<span class="tag" style="margin:0">${esc(r.status)}</span>`:""}</td>
      <td class="nw c-sc">${r.score!=null?`<span class="score" style="color:${r.score_hook==="fail"?"var(--bad)":r.score>=19?"var(--ok)":r.score>=15?"var(--accent)":"var(--bad)"}">${r.score}</span><small>/22</small>${r.score_version?` <small>v${r.score_version}</small>`:""}${r.score_hook==="fail"?`<br><small>hook needs revision</small>`:""}${r.score_complete?"":`<br><small title="only the total was recorded">total only</small>`}`:""}</td>
      <td class="nw c-x">${r.seconds!=null?r.seconds+" s":""}</td><td class="c-x">${r.words??""}</td><td class="nw c-x">${r.wpm?r.wpm+"/min":""}</td>
      <td class="nw c-sz" data-l="size">${r.size!=null?gb(r.size):r.on_disk?"":"not on disk"}</td><td class="nw c-lo" data-l="leftovers">${r.leftovers?gb(r.leftovers):r.on_disk?"-":""}</td>
      <td class="c-act">${r.leftovers&&r.has_video&&!r.rendering?`<button class="sm ghost" data-clean="${esc(r.name)}" data-gb="${gb(r.leftovers)}" data-up="${up?1:0}">Clean up</button>`:""}</td></tr>`}).join("")}
    </tbody></table></div></div>`;
  const bin=async()=>{const w=$("#hbinw"); if(!w) return; w.innerHTML=await binHtml();
    wireBin(restored=>restored?location.hash="#"+encodeURIComponent(restored):showHistory())};
  bin();
  let hf="";
  const hfilter=()=>{const q=$("#hq").value.toLowerCase();
    document.querySelectorAll("tr[data-q]").forEach(tr=>tr.style.display=tr.dataset.q.includes(q)&&(!hf||(hf==="up"?tr.dataset.up==="1":tr.dataset.left==="1"))?"":"none")};
  $("#hq").oninput=hfilter;
  document.querySelectorAll("[data-hf]").forEach(a=>a.onclick=e=>{e.preventDefault(); hf=a.dataset.hf;
    document.querySelectorAll("[data-hf]").forEach(x=>x.classList.toggle("on",x===a)); hfilter()});
  if($("#cleanall")) $("#cleanall").onclick=async()=>{
    const btns=[...document.querySelectorAll("[data-clean]")];
    if(!btns.length) return;
    const notUp=btns.filter(b=>b.dataset.up!=="1").map(b=>b.dataset.clean);
    if(!confirm(`Delete the render leftovers of all ${btns.length} finished videos (${gb(left)})?\n\n`+btns.map(b=>"  "+b.dataset.clean+"  ("+b.dataset.gb+")").join("\n")
      +(notUp.length?`\n\nNot marked uploaded yet: ${notUp.join(", ")}`:"")
      +"\n\nKept for each: out.mp4, script, plan, voice, timings, storyboard sheets, notes.\nThis can't be undone (a new render makes them again).")) return;
    const all=$("#cleanall"), msg=$("#cleanmsg"); all.disabled=true;
    let freed=0, fails=[];
    for(const [k,b] of btns.entries()){
      const n=b.dataset.clean; all.textContent=`Cleaning ${k+1} of ${btns.length}: ${n}...`;
      b.disabled=true; b.textContent="Cleaning...";
      try{
        const r=await (await fetch("/api/cleanup/"+encodeURIComponent(n),{method:"POST",headers:{"X-Dashboard":"1"}})).json();
        if(r.error){fails.push(n+": "+r.error); b.disabled=false; b.textContent="Clean up"; continue}
        freed+=r.freed;
        b.replaceWith(Object.assign(document.createElement("span"),{textContent:"freed "+gb(r.freed),style:"color:var(--ok)"}));
      }catch(e){fails.push(n+": "+e); b.disabled=false; b.textContent="Clean up"}
    }
    all.textContent="Done"; msg.innerHTML=`<b style="color:var(--ok)">Freed ${gb(freed)}.</b>`+(fails.length?` Skipped: ${esc(fails.join("; "))}`:"");
  };
  document.querySelectorAll("[data-clean]").forEach(b=>b.onclick=async()=>{
    const n=b.dataset.clean;
    if(!confirm(`Delete the render leftovers of "${n}" (${b.dataset.gb})?\n\nKept: out.mp4, script, plan, voice, timings, storyboard sheets, notes.`
      +(b.dataset.up==="1"?"":"\n\nThis video isn't marked uploaded yet.")+"\n\nThis can't be undone (a new render makes them again).")) return;
    b.disabled=true; b.textContent="Cleaning...";
    const r=await (await fetch("/api/cleanup/"+encodeURIComponent(n),{method:"POST",headers:{"X-Dashboard":"1"}})).json();
    if(r.error){alert(r.error); b.disabled=false; b.textContent="Clean up"; return}
    b.replaceWith(Object.assign(document.createElement("span"),{textContent:"freed "+gb(r.freed),style:"color:var(--ok)"}));
  });
}

export {showHistory};
