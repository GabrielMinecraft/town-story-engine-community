// The Home page: what needs you.

import {S, $, esc, ic, setNav, gameOn, keepPlace, whenIdle} from "./core.js";
import {splitTitle, titleOf, posterHtml, renderList, vcard} from "./list.js";
import {healthBanner} from "./health.js";
import {splash} from "./splash.js";

// ------------------------------------------------ home: what needs you
const HICON={stalled:"alert",render:"spin",notes:"pencil",approve:"check",check:"alert",timing:"alert",upload:"upload"};
const HACT={stalled:["See what happened","render"],render:["Watch the render","render"],notes:["See the notes","notes"],
  approve:["Look and approve","approve"],check:["See the check","check"],timing:["Check the captions","timing"],
  upload:["Upload it","upload"]};
async function showHome(again){            // again: Home refreshing itself while a render runs
  S.current=null; setNav("home"); renderList(false);
  const box=$("#main"), shown=!!box.querySelector(".homegrid"); if(!shown) box.innerHTML=`<div class="page"><div class="phead"><div><h1>Home</h1>
    <p class="sub">Looking through your videos...</p></div></div></div>`;
  const [h,pg]=await Promise.all([fetch("/api/home").then(r=>r.json()),
    fetch("/api/progress-summary").then(r=>r.ok?r.json():null).catch(()=>null)]);
  if(location.hash.replace("#","")) return;            // moved on while loading
  const vids=h.videos, nItems=vids.reduce((a,v)=>a+v.items.length,0), ic_=h.idea_counts||{};
  const byName=Object.fromEntries(S.VIDS.map(v=>[v.name,v])), prog=S.VIDS.filter(v=>!v.uploaded);
  $("#homen").textContent=nItems||"";
  const hr=new Date().getHours(), hi=hr<12?"Good morning":hr<18?"Good afternoon":"Good evening";
  const go=(v,i)=>`#${encodeURIComponent(v.name)}?go=${HACT[i.kind]?HACT[i.kind][1]:"notes"}`;
  const first=vids[0];
  const hello=first?`<div class="hello"><div><h1>${hi}. ${vids.length===1?"One video is":vids.length+" videos are"} waiting on you.</h1>
      <p class="sub"><b>${esc(titleOf(first))}</b> is the best place to start: ${esc(first.items[0].text.charAt(0).toLowerCase()+first.items[0].text.slice(1))}.</p></div>
      <a class="btn btn-big" href="${go(first,first.items[0])}">${ic("play",16)} Start with ${esc(titleOf(first))}</a></div>`
    :`<div class="hello"><div><h1>${hi}. Nothing is waiting on you.</h1>
      <p class="sub">Every video is up to date. Pick an idea to make next, or ask the assistant for new pitches.</p></div>
      <a class="btn btn-big" href="#@ideas/next">${ic("bulb",16)} See the ideas</a></div>`;
  const steps=v=>{if(!v||!v.stages) return ""; const n=v.stages.findIndex(s=>!s.done);
    return `<div class="steps">${v.stages.map((s,i)=>`<i class="${s.done?"on":i===n?"now":""}" title="${esc(s.label)}${s.done?" (done)":""}"></i>`).join("")}</div>`};
  // Year in the Studio: from mid-December to mid-January, a way into the recap (tools/dash/year.js)
  const now=new Date(), recap=(now.getMonth()===11&&now.getDate()>=15)||(now.getMonth()===0&&now.getDate()<=15);
  const ry=now.getMonth()===0?now.getFullYear()-1:now.getFullYear();
  const yb=recap&&gameOn()?`<a class="ybanner" href="#@year/${ry}"><span class="ylantern sm" aria-hidden="true"></span>
      <span><b>Your ${ry} in the Studio is ready</b><small>Your year, added up: videos, best hook, your regulars.</small></span>
      <span class="btn">See your year ${ic("arrow",14)}</span></a>`:"";
  const page=`<div class="page">${hello}${yb}
    <div class="stats">
      <div class="stat ${nItems?"hot":""}"><div class="k">${ic("bell",14)} Needs you</div><div class="v">${nItems}</div>
        <div class="s">${vids.length?`in ${vids.length} video${vids.length>1?"s":""}`:"all clear"}</div></div>
      <a class="stat" href="#@videos/progress"><div class="k">${ic("film",14)} In progress</div><div class="v">${prog.length}</div>
        <div class="s">${esc(prog.map(v=>v.name).join(", ")||"nothing in the works")}</div></a>
      <a class="stat" href="#@videos/uploaded"><div class="k">${ic("upload",14)} Uploaded</div><div class="v">${S.VIDS.length-prog.length}</div>
        <div class="s">of ${S.VIDS.length} video${S.VIDS.length===1?"":"s"}</div></a>
      <a class="stat" href="#@ideas/all"><div class="k">${ic("bulb",14)} Ideas</div><div class="v">${h.ideas_total??0}</div>
        <div class="s">${ic_.next||0} up next &middot; ${ic_.new||0} new &middot; ${ic_.maybe||0} maybe</div></a>
    </div>
    <div class="homegrid"><div>
      <h2 class="h2">Needs you</h2>
      <div class="tasks">${vids.map(v=>{const lv=byName[v.name], tt=titleOf(v);
        return `<div class="task"><a href="#${esc(v.name)}" tabindex="-1" aria-hidden="true">${posterHtml(lv||v)}</a>
        <div style="min-width:0"><h3><a href="#${esc(v.name)}">${esc(tt)}</a>${tt!==v.name?`<code class="folder">${esc(v.name)}</code>`:""}</h3>
          <span class="ht">${esc(splitTitle(v.title)[1])}</span>
          ${v.items.map(i=>`<div class="hi k-${i.kind}">${ic(HICON[i.kind]||"arrow",16)}<span>${esc(i.text)}</span></div>
            ${(i.notes||[]).map(t=>`<div class="hn">&ldquo;${esc(t)}&rdquo;</div>`).join("")}`).join("")}
          ${steps(lv)}
          <div class="acts"><a class="btn" href="${go(v,v.items[0])}">${esc((HACT[v.items[0].kind]||["Open"])[0])}</a>
            <a class="btn ghost" href="#${esc(v.name)}">Open</a></div></div></div>`}).join("")
        ||`<div class="allgood">${ic("check",20)} Nothing is waiting on you right now.</div>`}</div>
      <h2 class="h2" style="margin-top:32px">Recent videos <a href="#@videos/all">All videos ${ic("arrow",14)}</a></h2>
      <div class="vgridc recent">${S.VIDS.slice(0,10).map(vcard).join("")}</div>
    </div>
    <div>${startCard(pg)||weekCard(pg)}${numbersCard(pg)}${(h.dated||[]).length?`<h2 class="h2">Saved for a date</h2>
      ${h.dated.map(d=>`<a class="nx nxdue" href="#@ideas/all" data-hidea="${d.id}" title="Open idea #${d.id}"><b>${ic("cal",14)} ${esc(d.text)}</b></a>`).join("")}`:""}
      <h2 class="h2">Up next <a href="#@ideas/next">All ideas ${ic("arrow",14)}</a></h2>
      ${h.ideas.map(i=>`<a class="nx" href="#@ideas/next"><b><span class="iid">#${i.id}</span>${esc(i.title)}</b>${i.rule?`<span class="rl">${esc(i.rule)}</span>`:""}</a>`).join("")
        ||`<p class="note">No ideas marked "next". Pick some on the <a href="#@ideas/all">Ideas</a> page.</p>`}</div>
    </div></div>`;
  // Home drawn again over itself (the refresh during a render, a break or a swapped challenge) keeps your place
  // (#25): focus back on the same link or button, and the same scroll
  if(again||shown) keepPlace(()=>{box.innerHTML=page},box); else box.innerHTML=page;
  box.querySelectorAll("[data-hidea]").forEach(a=>a.onclick=()=>{S.ideaJump=+a.dataset.hidea});   // opens that idea
  splash(box.querySelector(".hello"),h,pg);   // your own work joins the splash lines (game layer, tools/dash/splash.js)
  healthBanner();
  clearTimeout(homeT);
  if(h.videos.some(v=>v.items.some(i=>i.kind==="render"))) homeT=setTimeout(()=>whenIdle("home",()=>{if(!location.hash.replace("#","")) showHome(true)}),10000);
}
let homeT=null;

// "This week" (Golden Lantern): the weekly streak and one goal, from progress.py this_week(). The
// goal is the most useful thing for the week: channel numbers due, then getting a video out, then something new
// to try (a kit or a set nobody has used; it changes once a week).
function weekCard(pg){
  const w=pg&&pg.this_week; if(!w||!gameOn()) return "";     // the gamify switch hides it
  const s=w.streak|0, g=w.goal;
  const state=w.shipped?`<span class="wk-ok">${ic("check",13)} a video is out this week</span>`
    :w.is_break?`<span class="wk-dim">a break week: the streak waits</span>`
    :`<span class="wk-dim">nothing out yet &middot; ${w.days_left} day${w.days_left===1?"":"s"} left</span>`;
  return `<div class="wkcard"><div class="wk-top"><span class="ylantern sm" aria-hidden="true"></span>
      <div><b>This week</b><small>${esc(w.week)}</small></div>
      <div class="wk-streak" title="Weeks in a row with a video out (breaks and one missed week a month keep it)"><b>${s}</b><small>week${s===1?"":"s"} in a row</small></div></div>
    <div class="wk-state">${state}</div>
    ${upkeepLine(pg.upkeep,s)}
    ${g?`<a class="wk-goal k-${esc(g.kind)}" href="${esc(g.link)}"><b>${esc(g.text)}</b><small>${esc(g.why)}</small><span class="wk-go">${ic("arrow",14)}</span></a>`:""}
    ${challengeRow(w.challenge,pg.challenges)}
    ${!g&&!w.challenge?`<p class="note" style="margin:8px 0 0">Nothing to suggest: every kit and set has been tried. Nice.</p>`:""}
    ${nextRow(pg)}
    ${newRewards(pg)}
    ${breakRow(w)}
  </div>`;
}

// the three unlocks nearest to done (progress.py closest()), and what each becomes in the Studio. The full
// list is in the Studio, in your office's panel.
function nextRow(pg){
  const c=pg&&pg.next&&pg.next.closest; if(!c||!c.length) return "";
  return `<div class="wk-next"><div class="wk-nh">Next to earn <a href="#@studio" title="Every unlock, in your office's panel in the Studio">all ${pg.next.earned} of ${pg.next.total} ${ic("arrow",11)}</a></div>
    ${c.map(x=>`<div class="wk-ni" title="${esc(x.what)}"><span class="wk-nb"><i style="width:${Math.round(100*Math.min(1,x.have/x.need))}%"></i></span>
      <span><b>${esc(x.left.replace(/^./,ch=>ch.toUpperCase()))}</b>${x.piece?`<small>for ${esc(x.piece)}</small>`:""}</span></div>`).join("")}</div>`;
}

// new unlocks are celebrated in the Studio (studio.js celebrate(), which marks them seen); Home only points
// there, so someone who never opens the Studio still hears about them. Hidden with the gamify switch off.
function newRewards(pg){
  if(!gameOn()) return "";
  const n=((pg&&pg.unlocks)||[]).filter(u=>u.new).length; if(!n) return "";
  return `<a class="wk-new" href="#@studio"><span class="ylantern sm" aria-hidden="true"></span>
    <b>${n} new reward${n===1?"":"s"} in the Studio</b>${ic("arrow",13)}</a>`;
}

// plan a break (the streak waits through it, progress.py streaks()) for this week or next, or take one back.
// POST /api/progress-break; the command line does the same with progress --break / --unbreak.
function breakRow(w){
  const later=(w.breaks_ahead||[]).length?` Also planned: ${w.breaks_ahead.map(esc).join(", ")}.`:"";
  const undo=wk=>`<button class="sm ghost" data-brk="${esc(wk)}" data-on="0">Take it back</button>`;
  const add=(wk,label)=>`<button class="sm ghost" data-brk="${esc(wk)}" data-on="1">${label}</button>`;
  const bits=[];
  if(w.is_break) bits.push(`This week is a break. ${undo(w.week)}`);
  if(w.next_is_break) bits.push(`Next week (${esc(w.next_week)}) is a break. ${undo(w.next_week)}`);
  const offer=[!w.is_break&&!w.shipped?add(w.week,"This week"):"",!w.next_is_break?add(w.next_week,"Next week"):""].filter(Boolean);
  if(offer.length) bits.push(`Taking a break? ${offer.join(" ")}`);
  return `<div class="wk-break" title="A break week keeps the streak going but doesn't add to it.">${bits.map(b=>`<div>${b}</div>`).join("")}${later?`<div>${later.trim()}</div>`:""}
    <span id="wkBrkMsg" class="note" role="status"></span></div>`;
}
document.addEventListener("click",async e=>{
  const b=e.target.closest&&e.target.closest("[data-brk]"); if(!b) return;
  const wk=b.dataset.brk, on=b.dataset.on==="1";
  if(!confirm(on?`Mark ${wk} as a break? The streak waits through it (it doesn't add a week).`:`Take back the break in ${wk}? Without a video that week, it counts as a missed week again.`)) return;
  b.disabled=true;
  let r; try{r=await (await fetch("/api/progress-break",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify({week:wk,on})})).json()}
  catch(err){r={error:"the dashboard server didn't answer"}}
  if(r.error){b.disabled=false; const m=$("#wkBrkMsg"); if(m) m.innerHTML=`<b style="color:var(--bad)">${esc(r.error)}</b>`; return}
  showHome();
});

// Keeping the channel numbers current (progress.py upkeep()): beside the streak, never part of it. A week
// counts when it had numbers due and none was still missing GRACE days after it became due.
function upkeepLine(u,streak){
  if(!u) return "";
  const of=streak&&u.streak_weeks?`Numbers on time in ${u.streak_on_time} of the streak's ${u.streak_weeks} week${u.streak_weeks===1?"":"s"}`
    :`Numbers on time`;
  const now=u.overdue.length?` &middot; <b style="color:var(--bad)">${u.overdue.length} overdue</b>`:u.this_week===true?` &middot; on time this week`:"";
  return `<div class="wk-upkeep" title="A reading is overdue ${u.grace} days after it becomes due (day 2 and day 7). This never costs the streak; weeks with every number in on time unlock rewards.">
    ${ic("chart",12)} ${of}${now} &middot; ${u.weeks_kept} week${u.weeks_kept===1?"":"s"} kept up in all</div>`;
}

// The week's challenge (progress.py _challenge): checked from the files of a video that ships this
// week, so there's no "done" button. "Swap it" rerolls it once a week (POST /api/challenge-reroll).
function challengeRow(c,all){
  if(!c) return "";
  const L=all&&all.learned;
  const learned=L?`<small class="wk-learn">Last one: ${esc(L.text)} (${esc(L.video)}) kept ${L.retention}% at day 7,
    ${L.beat?"above":"below"} your ${L.average}% average. It counts either way: now you know.</small>`:"";
  return `<div class="wk-chal ${c.done?"done":""}"><div class="wk-ch-top"><small>Challenge &middot; ${esc(c.level)}${c.gentle?" (a gentle one)":""}${c.kind==="evidence"?" &middot; a test":""}</small>
      ${c.done?`<span class="wk-ok">${ic("check",13)} done with ${esc(c.video)}</span>`:c.can_reroll?`<button class="sm ghost" id="wkSwap">Swap it</button>`:""}</div>
    <b>${esc(c.text)}</b><small>${esc(c.how)}</small><small class="wk-why">${esc(c.why)}</small>
    ${!c.done?`<small class="wk-why">Done when a video that comes out this week does it.${all&&all.done?` ${all.done} done so far.`:""}</small>`:""}
    ${learned}<span id="wkSwapMsg" class="note" role="status"></span></div>`;
}
document.addEventListener("click",async e=>{
  const b=e.target.closest&&e.target.closest("#wkSwap"); if(!b) return;
  b.disabled=true;
  let r; try{r=await (await fetch("/api/challenge-reroll",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:"{}"})).json()}
  catch(err){r={error:"the dashboard server didn't answer"}}
  if(r.error){b.disabled=false; const m=$("#wkSwapMsg"); if(m) m.innerHTML=`<b style="color:var(--bad)">${esc(r.error)}</b>`; return}
  showHome();
});

// "Getting started": the path from setting up to a first upload (progress.py START), with the next step in
// plain words and what to say to the assistant. In place of "This week" until the first upload, then gone for good.
// Shown for beginners, or anyone who turns it on in Settings (start.show, worked out by the server). Guidance, not
// game, so the gamify switch leaves it on.
function startCard(pg){
  const st=pg&&pg.start; if(!st||!st.show) return "";
  const path=st.steps.slice(0,st.path), nxt=path.find(x=>!x.done), n=path.filter(x=>x.done).length;
  if(!nxt) return "";
  return `<div class="gscard"><div class="wk-top"><span class="ylantern sm" aria-hidden="true"></span>
      <div><b>Getting started</b><small>${n} of ${path.length} steps to your first upload</small></div></div>
    <div class="gs-next"><small>Next</small><b>${esc(nxt.title)}</b><span>${esc(nxt.next)}</span>
      <span class="gs-say">${ic("chat",13)} ${esc(nxt.say)}</span></div>
    <ol class="gs-steps">${path.map(x=>`<li class="${x.done?"done":x===nxt?"now":""}">${x.done?ic("check",13):`<i aria-hidden="true"></i>`}
      <span>${esc(x.title)}</span>${x.done?`<span class="vh">(done)</span>`:""}</li>`).join("")}</ol>
    ${newRewards(pg)}
    <p class="note" style="margin:8px 0 0;font-size:.75rem">Each step also hangs a certificate in your <a href="#@studio">Studio</a> office. Hide this card in <a href="#@settings/lantern">Settings</a>.</p>
  </div>`;
}

// "Enter numbers": every video with a channel reading due (progress.py readings_due(), oldest first), each
// opening its numbers form on the Channel page. Gone when nothing is due. Upkeep, not game, so the gamify switch
// leaves it on.
function numbersCard(pg){
  const due=(pg&&pg.readings&&pg.readings.due)||[]; if(!due.length) return "";
  const grace=(pg.upkeep&&pg.upkeep.grace)||3;        // overdue this many days after it became due
  const ago=s=>{const n=Math.round((Date.now()-new Date(s+"T00:00"))/864e5);
    return n>=grace?`<b style="color:var(--bad)">overdue, ${n} days</b>`:n<=0?"due today":n===1?"due since yesterday":`due ${n} days`};
  const top=due.slice(0,5), more=due.length-top.length;
  // where the numbers come from, and a tag per row when you post to more than one platform
  const pfs=pg.readings.platforms||["youtube"], LBL={youtube:"YouTube",tiktok:"TikTok"}, many=pfs.length>1;
  const from=pfs.map(p=>LBL[p]+" Studio").join(" and ");
  return `<div class="nbcard"><div class="nb-top">${ic("chart",16)}<div><b>Enter numbers</b>
      <small>${due.length} reading${due.length===1?"":"s"} from ${esc(from)}. Day 7 settles a video for records.</small></div></div>
    ${top.map(d=>`<a class="nb-row" href="#@channel/${encodeURIComponent(d.name)}/${esc(d.platform||"youtube")}"><span><b>${esc(d.name)}</b> <span class="nb-day d${d.day}">day ${d.day}</span>${many?` <span class="nb-day">${esc(LBL[d.platform]||d.platform)}</span>`:""}</span>
      <small>${ago(d.since)}</small>${ic("arrow",13)}</a>`).join("")}
    ${more?`<a class="nb-more" href="#@channel">and ${more} more on the Channel page ${ic("arrow",13)}</a>`:""}
  </div>`;
}

export {showHome};
