// The video page's Upload panel (title, description, thumbnail), scorecard and before/after compare.

import {S, $, esc, ic} from "./core.js";
import {show} from "./video.js";
import {openLb} from "./lightbox.js";

// ------------------------------------------------ upload panel + before/after (video page)
function uploadHtml(v){
  if(!v.video) return "";
  const u=v.upload;
  // the TikTok caption when you post there (TikTok has no title), counts against each limit, and a note when
  // settings' Upload text filled something in. the ledger's status (uploaded or scheduled for a date) and a note.
  const tt=(u.platforms||[]).includes("tiktok"), yt=(u.platforms||["youtube"]).includes("youtube"), L=u.limits||{};
  const cnt=(id,max)=>`<span class="ucc" data-ucc="${id}" data-max="${max}"></span>`;
  const lg=u.ledger||{}, today=new Date(Date.now()-new Date().getTimezoneOffset()*6e4).toISOString().slice(0,10);
  const many=(u.platforms||[]).length>1;
  return `<section id="s-upload"><h3 aria-level="2">Text to paste</h3>
    <p class="note">Ready-to-paste text for ${tt&&yt?"YouTube and TikTok":tt?"TikTok":"YouTube"}. It starts as search-friendly suggestions (the script's first line as the title, hashtags at the end of the description, keyword tags${(u.from_defaults||[]).length?", and your <a href=\"#@settings/upload\">Upload text</a> defaults":""});
      <b>Save</b> keeps your edits.</p>
    <div class="uf">
      <label>Title ${cnt("ut",L.title||100)} <button class="sm ghost" data-copy="ut">${ic("copy",12)} Copy</button></label><input id="ut" value="${esc(u.title)}">
      <small class="note">Put the words people would search for first: the rule, then "Roblox Story".</small>
      <label>Description ${cnt("ud",L.description||5000)} <button class="sm ghost" data-copy="ud">${ic("copy",12)} Copy</button></label><textarea id="ud" rows="5">${esc(u.description)}</textarea>
      <small class="note">The first line shows in search results. Hashtags go on the last line; YouTube shows the first three above the title.</small>
      <label>Tags ${cnt("ug",L.tags||500)} <button class="sm ghost" data-copy="ug">${ic("copy",12)} Copy</button></label><input id="ug" value="${esc(u.tags)}" placeholder="in this town, roblox story, shorts">
      <small class="note">For YouTube Studio's Tags box (Show more &gt; Tags): plain words separated by commas, no #.</small>
      <small class="note" id="ughash" style="color:var(--accent)${u.tag_hashtags?"":";display:none"}">These look like hashtags. Hashtags work at the end of the description; this box is for plain keywords.</small>
      ${tt?`<label>TikTok caption ${cnt("utt",L.tiktok_caption||2200)} <button class="sm ghost" data-copy="utt">${ic("copy",12)} Copy for TikTok</button></label>
        <textarea id="utt" rows="3" placeholder="the hook line, then #hashtags">${esc(u.tiktok_caption||"")}</textarea>`:""}
      <div style="display:flex;gap:8px;margin-top:12px;align-items:center"><button id="usave">Save</button><span id="usmsg" class="note" role="status"></span></div></div>
    ${yt?`<div class="uledger"><b>Captions file</b> ${u.srt?`<a href="${u.srt}" download="${esc(v.name)}.srt">${ic("doc",12)} Download ${esc(v.name)}.srt</a>`
      :!("srt" in u)?`<span class="note" style="color:var(--accent)">the dashboard is older than this page: restart it (<code>python make_video.py dashboard</code>) to get the link</span>`
      :`<span class="note">needs the voice's word timings (timings.json) first</span>`}
      <small class="note" style="display:block;margin-top:4px">Every spoken word with its timing. The captions in the video are part of the picture, so YouTube can't read them; this file lets search read the whole story.
        In YouTube Studio: <b>Subtitles</b> &gt; the video &gt; <b>Add language</b> (English) &gt; <b>Upload file</b> &gt; <b>With timing</b>.
        Viewers only see these captions if they turn on CC.</small></div>`:""}
    <div class="uledger"><b>Ledger</b> <span class="note">${lg.in_ledger?`now: <code>${esc(lg.status)}</code>`:"no row yet: saving adds one"}</span>
      <div class="ul-row">
        <select id="ulkind"><option value="uploaded" ${lg.kind!=="scheduled"?"selected":""}>Uploaded on</option><option value="scheduled" ${lg.kind==="scheduled"?"selected":""}>Scheduled for</option></select>
        <input id="uldate" type="date" value="${esc(lg.date||today)}">
        <input id="ulnote" class="wide" maxlength="300" value="${esc(lg.kind?lg.note:"")}" placeholder="note (optional), e.g. re-uploaded with a new title">
        <button id="ulsave" class="ghost">Save to the ledger</button></div>
      ${many?`<div class="ul-row"><span class="note">Posted to:</span>
        ${u.platforms.map(p=>`<label style="display:inline"><input type="checkbox" data-posted="${p}" style="width:auto" ${(u.posted||[]).includes(p)?"checked":""}> ${esc(u.labels[p]||p)}</label>`).join("")}</div>`:""}
      <small class="note">A scheduled video counts for the streak from its date. ${lg.kind===""&&lg.in_ledger?"Saving replaces the status above.":""}</small>
      <span id="ulmsg" class="note" role="status"></span></div></section>
    <section id="s-thumb"><h3 aria-level="2">Thumbnail</h3>
    <div class="ut"><div class="tprev">${u.thumbnail?`<img src="${u.thumbnail}" class="thumbimg" data-single="${u.thumbnail}" alt="thumbnail" role="button" tabindex="0" aria-label="Thumbnail: see it big">
        <a href="${u.thumbnail}" download="${esc(v.name)}_thumbnail.jpg" class="note">download full size</a>`
        :`<div class="poster ph">${ic("image",24)}</div><span class="note">No thumbnail yet.</span>`}</div>
      <div class="topts"><label>Title on the thumbnail</label>
      <input id="uttext" value="${esc(u.thumb_text)}" placeholder="empty = no title">
      <small class="note">Write one word in CAPS to colour it, e.g. "The BIG Day".</small>
      <div class="trow">
        <label class="mini">Position<select id="utpos">${["auto","top","middle","bottom"].map(p=>`<option${p===u.thumb_pos?" selected":""}>${p}</option>`).join("")}</select></label>
        <label class="mini">Colour<select id="utacc">${u.thumb_accents.map(c=>`<option${c===u.thumb_accent?" selected":""}>${c}</option>`).join("")}</select></label>
        <label class="mini">Zoom<select id="utzoom" title="zoom onto the characters">${u.thumb_zooms.map(z=>`<option value="${z}"${z===u.thumb_zoom?" selected":""}>${z==="auto"?"auto":z==="1.0"?"no zoom":z+"x"}</option>`).join("")}</select></label></div>
      <div class="trow"><button id="upicks">${ic("star",14)} Show the best frames</button>
        <button id="uauto" class="ghost">Pick the best frame for me</button></div>
      <div class="trow"><button id="uthumb" class="ghost">Use the player's current frame</button>
        ${u.thumbnail&&u.thumb_t!=null?`<button id="uremake" class="ghost">Redo title (same frame, ${u.thumb_t}s)</button>`:""}</div>
      <small class="note">To use a frame of your own: pause the player on the right on it, then click "Use the player's current frame".</small></div></div>
    <div id="upickbox"></div></section>`;
}
function scoreHtml(v){
  const s=v.scorecard;
  if(!s) return "";
  const tot=s.total, pct=tot!=null?tot/s.max:0, col=s.hook==="fail"?"var(--bad)":tot==null?"var(--dim)":tot>=19?"var(--ok)":tot>=s.write_at?"var(--accent)":"var(--bad)";
  const diff=s.complete&&s.recorded_total!==tot;
  return `<section id="s-score"><h3 aria-level="2">Scorecard
      <span class="scoretot" style="color:${col}">${tot!=null?tot:"?"}<small>/${s.max}</small></span></h3>
    <div class="bar" style="max-width:420px"><i style="width:${Math.round(pct*100)}%;background:${col}"></i></div>
    <p class="note">${s.version===1?`Legacy rubric (v1): ${s.write_at}+ of ${s.max}.`:`Story rubric (v2): ${s.write_at}+ of ${s.max} and no zero on hook questions 1–3. Production difficulty is separate.`}
      ${s.has_breakdown?`${s.scored} of 11 scored${s.complete?"":` (${s.breakdown_total??0} points so far; finish all 11 for a total)`}.`
        :"<b>Breakdown not recorded</b>: click a score on each question to fill it in."}
      ${s.has_breakdown&&!s.complete&&s.recorded_total!=null?` Previous score: ${s.recorded_total}/${s.max}.`:""}
      ${diff?` <b style="color:var(--accent)">The saved header ${s.recorded_total==null?"is missing":`says ${s.recorded_total}/${s.max}`}; showing the breakdown's sum.</b>`:""}
      Saved to <code>${esc(v.plan_doc.path)}</code>.</p>
    ${s.version===2?`<p class="note" style="color:${s.hook==="fail"?"var(--bad)":s.hook==="pass"?"var(--ok)":"var(--dim)"}">${s.hook==="fail"?"Hook needs revision before writing, regardless of total.":s.hook==="pass"?"Hook checks passed.":"Score all three hook questions to check readiness."}</p>`:""}
    <div class="sc">${s.items.map(i=>`<div class="sq"><span class="sn">${i.n}</span><span class="sqq">${esc(i.q)}${i.note?`<small>${esc(i.note)}</small>`:""}</span>
      <span class="sb">${i.opts.map((o,k)=>`<button class="sm ${i.score===k?"on s"+k:"ghost"}" data-sq="${i.n}" data-sv="${k}" title="${k}: ${esc(o)}">${k} &middot; ${esc(o)}</button>`).join("")}</span></div>`).join("")}</div>
  </section>`;
}
function wireScore(v,name){
  document.querySelectorAll("[data-sq]").forEach(b=>b.onclick=async()=>{
    const n=+b.dataset.sq, k=+b.dataset.sv, cur=v.scorecard.items[n-1].score;
    const r=await fetch("/api/score/"+encodeURIComponent(name),{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},
      body:JSON.stringify({n,score:cur===k?null:k,version:v.scorecard.version})});
    if(!r.ok) return alert("Could not save: "+await r.text());
    show(name,true);
  });
}
function compareHtml(v){
  if(!v.video||!v.video_prev) return "";
  return `<section><details id="s-compare"><summary><b>Before / after</b> <span class="note">compare with the previous version
      (${new Date(v.video_prev.when*1000).toLocaleString()})</span></summary>
    <div class="cmp"><div><label>previous</label><video id="vprev" controls preload="metadata" src="${v.video_prev.url}"></video></div>
    <div><label>now</label><video id="vnow" controls preload="metadata" src="${v.video.url}"></video></div></div>
    <button id="cmpplay" class="sm">${ic("play",12)} Play both together</button> <button id="cmppause" class="sm ghost">Pause both</button></details></section>`;
}
function wireUpload(v,name){
  if(!v.video) return;
  // "Copied" and "Saved" stay up until the next change (#25): a copy button goes back when its text changes or
  // another one is used, the Saved line goes when any of the text changes
  const copyBtns=[...document.querySelectorAll("[data-copy]")], uncopy=b=>{if(b.dataset.was) b.innerHTML=b.dataset.was};
  copyBtns.forEach(b=>{b.dataset.was=b.innerHTML;
    const el=$("#"+b.dataset.copy); if(el) el.addEventListener("input",()=>uncopy(b));
    b.onclick=async()=>{
      try{await navigator.clipboard.writeText(el.value)}catch(e){el.select();document.execCommand("copy")}
      copyBtns.forEach(uncopy); b.innerHTML=ic("check",12)+" Copied"}});
  const up=async body=>{const r=await (await fetch("/api/upload/"+encodeURIComponent(name),{method:"POST",
      headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)})).json();
    if(r.error&&body.action!=="save"&&body.action!=="status") alert(r.error); return r};   // save / status show it inline
  const txt=()=>({title:$("#ut").value,description:$("#ud").value,tags:$("#ug").value,...($("#utt")?{tiktok_caption:$("#utt").value}:{})});
  const counts=()=>document.querySelectorAll("[data-ucc]").forEach(x=>{const el=$("#"+x.dataset.ucc), m=+x.dataset.max;
    const n=x.dataset.ucc==="utt"?[...el.value.trim()].reduce((a,c)=>a+(c.codePointAt(0)>0xffff?2:1),0):el.value.trim().length;   // TikTok counts UTF-16
    x.innerHTML=`${n}/${m}`; x.classList.toggle("over",n>m)});
  ["ut","ud","ug","utt"].forEach(id=>{const el=$("#"+id); if(el) el.addEventListener("input",()=>{counts(); const m=$("#usmsg"); if(m) m.innerHTML=""})}); counts();
  $("#ug").addEventListener("input",()=>$("#ughash").style.display=$("#ug").value.includes("#")?"":"none");
  $("#usave").onclick=async()=>{const r=await up({action:"save",...txt()});
    $("#usmsg").innerHTML=r.error?`<b style="color:var(--bad)">${esc(r.error)}</b>`:`<span style="color:var(--ok)">${ic("check",12)} Saved</span>`};
  $("#ulsave").onclick=async()=>{
    const kind=$("#ulkind").value, date=$("#uldate").value;
    if(!confirm(kind==="scheduled"?`Set this video to "scheduled for ${date}" in my-notes/video-ledger.md?`:`Set this video's status to "uploaded on ${date}" in my-notes/video-ledger.md? (The numbers are asked for 2 and 7 days after that.)`)) return;
    // posting to both: the ticks say which platforms' numbers will be asked for; none ticked = not sent
    const posted=[...document.querySelectorAll("[data-posted]")].filter(c=>c.checked).map(c=>c.dataset.posted);
    const r=await up({action:"status",kind,date,note:$("#ulnote").value,title:$("#ut").value,...(posted.length?{platforms:posted}:{})});
    if(r.error){$("#ulmsg").innerHTML=`<b style="color:var(--bad)">${esc(r.error)}</b>`; return}
    show(name,true)};  const tset=()=>({text:$("#uttext").value,pos:$("#utpos").value,accent:$("#utacc").value,zoom:$("#utzoom").value});
  $("#upicks").onclick=async()=>{
    const b=$("#upicks"), box=$("#upickbox"); b.disabled=true; b.textContent="Finding the best frames...";
    box.innerHTML=`<p class="note">Scoring every frame and drawing the top 8 (about 20-40 s).</p>`;
    const r=await up({action:"picks",...tset()}); b.disabled=false; b.textContent="Show the best frames";
    if(r.error||!r.picks){box.innerHTML=""; return}
    if(!r.picks.length){box.innerHTML=`<p class="note">No frames found.</p>`; return}
    box.innerHTML=`<p class="note" style="margin-top:12px"><b>Best frames</b>, best first. Click one to make it the thumbnail
        (uses the title / position / colour / zoom above; change them and click "Show the best frames" again to compare).</p>
      <div class="pickgrid">${r.picks.map((p,i)=>`<figure data-t="${p.t}" role="button" tabindex="0" aria-label="Make frame ${i+1}, at ${p.t.toFixed(2)} s, the thumbnail"><img src="${p.url}" loading="lazy" alt="">
        <figcaption>#${i+1} · ${p.t.toFixed(2)}s${p.who?` · ${esc(p.who)}${p.face?" "+esc(p.face):""}`:""}</figcaption></figure>`).join("")}</div>`;
    box.querySelectorAll("figure").forEach(f=>f.onclick=async()=>{
      box.querySelectorAll("figure").forEach(x=>x.classList.remove("on")); f.classList.add("on");
      const r2=await up({action:"thumb",t:parseFloat(f.dataset.t),...tset()}); if(!r2.error) show(name,true)});
  };
  $("#uthumb").onclick=async()=>{const vid=$("#mainvid"); const r=await up({action:"thumb",t:vid?vid.currentTime:0,...tset()}); if(!r.error) show(name,true)};
  $("#uauto").onclick=async()=>{const r=await up({action:"thumb",t:"auto",...tset()}); if(!r.error) show(name,true)};
  if($("#uremake")) $("#uremake").onclick=async()=>{const r=await up({action:"thumb",t:null,...tset()}); if(!r.error) show(name,true)};
  const img=document.querySelector(".thumbimg"); if(img) img.onclick=()=>{S.gallery=[img.dataset.single];S.caps=["thumbnail"];openLb(0)};
  if($("#cmpplay")){
    const a=$("#vprev"), b=$("#vnow");
    $("#cmpplay").onclick=()=>{b.currentTime=a.currentTime; a.play(); b.play()};
    $("#cmppause").onclick=()=>{a.pause(); b.pause()};
  }
}

export {uploadHtml, scoreHtml, wireScore, compareHtml, wireUpload};
