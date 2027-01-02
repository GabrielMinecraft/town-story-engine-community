// The Settings page (settings.json; keys.env is never shown or changed here).

import {S, $, esc, ic, setNav, labBadge} from "./core.js";
import {renderList} from "./list.js";
import {showUpdates} from "./help.js";

// ------------------------------------------------ settings (settings.json; keys.env is never shown or changed here)
// The dashboard's looks: each is a [data-look=...] block in tools/themes.css; settings.py THEMES lists the names
// the server accepts (its first one is the default).
const THEMES=[["studio_dark","Studio Dark","Dark and amber, calm and roomy."],["block_party","Block Party","Chunky, colourful and game-like."],
  ["clean_light","Clean Light","Bright and simple."],
  ["auto","Auto","Clean Light or Studio Dark, following your computer's light or dark mode."],
  ["high_contrast","High Contrast","For low vision: white on black, strong borders and thick focus rings."],
  ["high_contrast_light","High Contrast Light","The same, black on white."],
  ["storyboard_paper","Storyboard Paper","Cream paper and pencil ink: a warmer light theme."],
  // earned ones (progress.py THEME_UNLOCKS); the server sends what each still needs in theme_locks
  ["golden_lantern","Golden Lantern","Deep brown and warm gold, with a lantern glow."],
  ["neon_circuit","Neon Circuit","Near-black with cyan and magenta, glowing edges."],
  ["silver_screen","Silver Screen","Black and silver like an old cinema, with a film strip."],
  ["copper_wire","Copper Wire","Charcoal, bright copper and verdigris, with circuit traces."]];
// "auto" has no block of its own: <body data-pref="auto"> and the script after <body> pick the look (window.autoLook)
const lookOf=t=>t==="auto"?(window.autoLook?window.autoLook():"studio_dark"):t;
const MINI=k=>`<div class="tmini" data-look="${k}"><div class="r"><i class="on"></i><i></i><i></i><i></i></div>
          <div class="m"><b>Needs you</b><div class="c"></div><div class="c"></div><span class="p">Approve</span></div></div>`;
// One section at a time (the left list is tabs): #@settings/<tab> opens one, and the last one is remembered.
// Unsaved changes are kept across tabs (they're only hidden); a dot marks each tab that has some.
let sTab=localStorage.getItem("settingsTab")||"theme";
async function showSettings(tab){
  if(tab) sTab=tab;
  S.current=null; setNav("settings"); renderList();
  const s=await (await fetch("/api/settings")).json(), v=s.values;
  const U=v.upload||{}; ["title_pattern","footer","tags","hashtags","tiktok_hashtags"].forEach(k=>v["up_"+k]=U[k]||"");   // flat for the form
  const tiktok=String(v.platforms||"").includes("tiktok");
  const PROV={edge:"Edge: free, Microsoft's online voices (needs internet)",kokoro:"Kokoro: free, runs on this computer, works offline",
    elevenlabs:"ElevenLabs: the best voices, needs a key"};
  const key=n=>s.keys.find(k=>k.name===n);
  const voiceRow=p=>`<label class="sl">${p==="edge"?"Edge":p==="kokoro"?"Kokoro":"ElevenLabs"} voice
      <input id="s_${p}_voice" list="vl_${p}" value="${esc(v[p+"_voice"]||"")}" spellcheck="false">
      <datalist id="vl_${p}">${s.voices[p].map(([id,d])=>`<option value="${esc(id)}">${esc(d)}</option>`).join("")}</datalist>
      <small>${s.voices[p].map(([id,d])=>`<a href="#" data-pick="${p}" data-v="${esc(id)}">${esc(id)}</a> ${esc(d)}`).join(" &middot; ")}</small></label>`;
  const SECS=[["s-theme","Appearance","palette"],["s-voice","Voice","mic"],["s-captions","Captions","image"],["s-music","Music","music"],["s-render","Rendering","cpu"],["s-crowd","Crowd","user"],
    ["s-channel","Where you post","chart"],["s-upload","Upload text","upload"],["s-lantern","Streaks & rewards","bulb"],["s-level","How you work","chat"],["s-labs","Labs","flask"],["s-keys","Keys","key"],
    ["s-updates","Updates","download"]];
  if(!SECS.some(x=>x[0]==="s-"+sTab)) sTab="theme";
  const CAPS={word:["One word","One word at a time, lowercase, in the middle (the house style)."],
    group:["Phrases","2-4 words at a time; the word being said is yellow."],
    caps_top:["Caps on top","One word at a time in CAPS above the heads. Clashes with a title caption."],
    lower_mid:["Small, lower","One small word at a time, a little below the middle."]};
  const mdb=String(v.music_db??21), mdbOff=mdb==="off"||+mdb>=100;
  const sh=k=>{const [,n,i]=SECS.find(x=>x[0]===k); return `<h3 aria-level="2" class="wic"><span class="sic">${ic(i,16)}</span>${n}</h3>`};
  $("#main").innerHTML=`<div class="page spage"><div class="phead"><div><h1>Settings</h1><p class="sub">Saved to <code>settings.json</code>; only
      what you change is written. Your private keys (<code>keys.env</code>) are never shown or changed here.</p></div></div>
    <div class="slay"><nav class="snav" role="tablist">${SECS.map(([k,n,i])=>`<a href="#@settings/${k.slice(2)}" data-to="${k}" role="tab">${ic(i,16)}<span>${n}</span><i class="tdot" title="unsaved changes"></i></a>`).join("")}</nav><div class="smain">
    <section id="s-theme">${sh("s-theme")}<p class="note">How the dashboard looks. It changes straight away and is saved in
      <code>settings.json</code>, so every browser on this computer gets it.</p>
      <div class="themes">${THEMES.filter(([k])=>s.themes.includes(k)).map(([k,n,d])=>{const lk=(s.theme_locks||{})[k]&&k!==v.theme;
        return `<button class="theme ${k===v.theme?"on":""} ${lk?"locked":""}" data-theme="${k}" ${lk?`aria-disabled="true" data-left="${esc(s.theme_locks[k])}"`:""}>
        ${k==="auto"?`<div class="tsplit">${MINI("studio_dark")}${MINI("clean_light")}</div>`:MINI(k)}
        <span class="nm"><span class="tick">${ic(lk?"lock":"check",15)}</span>${esc(n)}${k===s.themes[0]?`<span class="tag">default</span>`:""}</span>
        <small>${lk?`<b>Earn it:</b> ${esc(s.theme_locks[k])}`:esc(d)}</small></button>`}).join("")}</div>
      ${Object.keys(s.theme_locks||{}).length?`<p class="note" style="margin:10px 0 0">Golden Lantern, Neon Circuit, Silver Screen and Copper Wire are earned
        (Settings &gt; Streaks &amp; rewards). With that switch off, every theme is open.</p>`:""}
      <p class="note" id="thmsg" role="status" style="margin:10px 0 0"></p></section>
    <section id="s-channel">${sh("s-channel")}<div class="sg">
      <label class="sl"><span>Where you post <select id="s_platforms" style="width:auto;margin-left:6px">${[["youtube","YouTube"],["tiktok","TikTok"],
          ["youtube,tiktok","Both, records from YouTube"],["tiktok,youtube","Both, records from TikTok"]].map(([k,n])=>`<option value="${k}" ${k===v.platforms?"selected":""}>${n}</option>`).join("")}</select></span>
        <small>Which numbers the Channel page and Home's "Enter numbers" card ask for. Posting to both: each video gets its readings on each,
          and records and hook averages use the first one, since the two audiences behave differently. Saved with the Save button.</small></label>
      </div></section>
    <section id="s-lantern">${sh("s-lantern")}<p class="note">These switches save as soon as you click them.</p><div class="sg">
      <label class="sl"><span><input type="checkbox" data-flag="gamify" ${v.gamify!==false?"checked":""}> Golden Lantern (streaks and rewards)</span>
        <small>Home's "This week" card and year banner, and the Studio's trophies, lanterns, plaque and celebrations. Turned off,
          they're hidden but your progress is still counted, so turning it back on loses nothing. Channel numbers due still show.</small></label>
      <label class="sl"><span><input type="checkbox" data-flag="unlock_sound" ${v.unlock_sound?"checked":""}> Chime for a new reward</span>
        <small>A short chime in the Studio when something new is unlocked. Separate from the Studio's Sound button (footsteps and room sounds).</small></label>
      <label class="sl"><span><input type="checkbox" data-flag="numbers_reminder" ${v.numbers_reminder!==false?"checked":""}> Remind me about channel numbers</span>
        <small>When numbers are due, the assistant mentions it once a day at the start of a session and offers to type them in.
          For days you don't open the dashboard. The Enter numbers card on Home shows either way.</small></label>
      <label class="sl"><span><input type="checkbox" data-flag="getting_started" ${v.getting_started?"checked":""}> "Getting started" card on Home</span>
        <small>The steps from setting up to your first upload, and what to say to the assistant for each. On for beginners;
          it goes away by itself after your first upload.</small></label>
      </div><p class="note" id="flmsg" role="status" style="margin:6px 0 0"></p></section>
    <section id="s-voice">${sh("s-voice")}<p class="note">Used the next time a voice is made. Videos that already have a voice keep it until it's
      made again (a video's Script &amp; voice tab, <b>Make the voice again</b>, or <code>python make_video.py voice &lt;name&gt; --redo</code>). If the voice you pick fails, Kokoro is tried next if it is set up (it stays on your computer); your script is never sent to an online voice you didn't pick.</p>
      <div class="sg">
      <label class="sl">Voice maker<select id="s_provider">${s.providers.map(p=>`<option value="${p}" ${p===v.provider?"selected":""}>${esc(PROV[p]||p)}</option>`).join("")}</select>
        <small id="provnote"></small></label>
      <label class="sl">Speed <span class="sv" id="sv_speed"></span><input type="range" id="s_speed" min="0.5" max="2" step="0.01" value="${v.speed??1.1}">
        <small>1.0 = normal. Shorts usually sound best a little fast (1.1).</small></label>
      <label class="sl">Pitch <span class="sv" id="sv_pitch"></span><input type="range" id="s_pitch" min="0.5" max="2" step="0.01" value="${v.pitch??1}">
        <small>1.0 = the voice as it is. Higher sounds younger.</small></label>
      <label class="sl"><span><input type="checkbox" id="s_clear" ${v.clear?"checked":""}> Clear voice</span>
        <small>Less boom and a touch more presence. Good with a higher pitch. Needs FFmpeg.</small></label>
      ${s.providers.map(voiceRow).join("")}
      <label class="sl">ElevenLabs stability <span class="sv" id="sv_stability"></span><input type="range" id="s_stability" min="0" max="1" step="0.01" value="${v.stability??0.45}">
        <small>ElevenLabs only. Lower = livelier and more varied, higher = steadier. 0.45 is the usual.</small></label>
      <label class="sl">ElevenLabs style <span class="sv" id="sv_style"></span><input type="range" id="s_style" min="0" max="1" step="0.01" value="${v.style??0}">
        <small>ElevenLabs only. Higher = more acted and dramatic (a bit slower to make). 0 = off.</small></label></div></section>
    <section id="s-captions">${sh("s-captions")}<p class="note">The words on screen for every video, used the next time captions are drawn
      (<code>preview</code>, <code>final</code> or <code>post</code>). A video's plan.json <code>"captions"</code>, <code>"caption_color"</code> or
      <code>"watermark"</code> still wins. The pictures are drawn by the same code as a real render.</p>
      <div class="capgrid">${s.caption_modes.map(m=>`<label class="capopt ${m===v.captions?"on":""}"><input type="radio" name="s_captions" value="${m}" ${m===v.captions?"checked":""}>
        <img data-cap="${m}" alt="" loading="lazy"><b>${esc((CAPS[m]||[m])[0])}</b><small>${esc((CAPS[m]||["",""])[1])}</small></label>`).join("")}</div>
      <div class="sg">
      <label class="sl">Caption colour <span class="sv" id="sv_ccol"></span>
        <span class="crow"><input type="color" id="s_ccol_pick" value="${esc(v.caption_color||"#ffffff")}">
        <button type="button" class="sm ghost" id="s_ccol_white">White</button></span>
        <input type="hidden" id="s_caption_color" value="${esc(v.caption_color||"")}">
        <small>The spoken words in this colour instead of white. Highlighted words keep their gold or red; titles stay white.</small></label>
      <label class="sl">Watermark<input id="s_watermark" value="${esc(v.watermark||"")}" maxlength="40" placeholder="empty = no watermark" spellcheck="false">
        <small>Your channel name, small and see-through, low in the frame under the captions.</small></label></div></section>
    <section id="s-music">${sh("s-music")}<p class="note">The music under every video, used the next time a video is mixed
      (<code>preview</code>, <code>final</code> or <code>post</code>). A video's own <code>audio/music</code> file, or <code>"music"</code> in its
      plan.json, still wins. The level under the voice is <code>music_db</code>.</p>
      <div class="sg"><label class="sl">Music<select id="s_music">${[["library","Your music folder: a track from assets/music, the same one for each video (soft synth if it's empty)"],
        ["bed","Soft synth: the quiet built-in marimba bed"],["upbeat","Upbeat synth: an energetic track made for each video, to its length"],
        ["musicbox","Music box: a creepy wind-up melody with echo, for spooky stories"],
        ["off","No music"],...s.music_tracks.map(t=>[t,"Always this track: "+t.split("/").pop()]),
        ...(["library","bed","upbeat","musicbox","off",...s.music_tracks].includes(v.music)?[]:[[v.music,"Always this track: "+v.music]])]
        .map(([k,d])=>`<option value="${esc(k)}" ${k===v.music?"selected":""}>${esc(d)}</option>`).join("")}</select>
        <small>Listen to your tracks under Assets &rarr; Music.</small></label>
      <label class="sl">Music level <span class="sv" id="sv_mdb"></span>
        <input type="range" id="s_mdb_n" min="6" max="40" step="1" value="${mdbOff?21:Math.min(40,Math.max(6,+mdb||21))}" ${mdbOff?"disabled":""}>
        <span><input type="checkbox" id="s_mdb_off" ${mdbOff?"checked":""}> No music at all</span>
        <small>How far under the voice the music sits, in dB: smaller = louder music. 21 is the usual; try 16 for louder.</small></label>
      <label class="sl">Loudness<select id="s_loudness">${[["standard","Standard: even and punchy, the usual for Shorts"],["dynamic","Dynamic: keeps whispers quiet and shouts loud (more contrast)"]]
        .map(([k,d])=>`<option value="${k}" ${k===v.loudness?"selected":""}>${esc(d)}</option>`).join("")}</select>
        <small>The last pass of the mix, at -14 LUFS either way. A video's plan.json <code>"loudness"</code> still wins.</small></label></div></section>
    <section id="s-render">${sh("s-render")}<div class="sg">
      <label class="sl">Beats drawn at the same time (final renders) <span class="sv" id="sv_jobs"></span>
        <input type="range" id="s_render_jobs" min="1" max="${Math.min(32,Math.max(8,s.cpus,+v.render_jobs||1))}" step="1" value="${v.render_jobs}">
        <small>More is faster but needs more memory; if a final render crashes, lower it. This computer has ${s.cpus} processor threads.</small></label>
      <label class="sl">Blender program<input id="s_blender" value="${esc(v.blender)}" placeholder="empty = find it automatically" spellcheck="false">
        <small>${s.blender_found?`Using: <code>${esc(s.blender_found)}</code>`:`<b style="color:var(--bad)">Blender wasn't found.</b> Install it free from blender.org, or paste the path to blender.exe.`}</small></label>
      <label class="sl">GPU backend<select id="s_gpu_backend">${s.gpu_backends.map(g=>`<option value="${g}" ${g===v.gpu_backend?"selected":""}>${
          g===""?"Blender's choice (the usual)":g==="opengl"?"OpenGL":g==="vulkan"?"Vulkan":g==="metal"?"Metal":esc(g)}</option>`).join("")}</select>
        <small>Leave it on Blender's choice. If Blender crashes or shows a black window as soon as a render starts (some laptops do),
          try OpenGL.</small></label>
    </div></section>
    <section id="s-crowd">${sh("s-crowd")}<p class="note">Who can walk by and chat in the background of every video. Tick your own
      characters to add them. They're saved in <code>settings.json</code>, which is never committed, so private characters stay on this computer.
      Characters in the shared crowd are always in it. Used the next time a video is staged; a story's own cast never shows up as an extra.</p>
      <input type="hidden" id="s_crowd_extras" value="${esc(v.crowd_extras||"")}">
      ${(()=>{const mine=new Set(String(v.crowd_extras||"").split(",").filter(Boolean));
        const card=c=>`<label class="crw ${c.shared?"fixed on":mine.has(c.name)?"on":""}" title="${c.shared?"In the shared crowd (bounce/moves/crowd.py)":"Click to add or remove"}">
          <input type="checkbox" ${c.shared?"checked disabled":`data-crowd="${esc(c.name)}" ${mine.has(c.name)?"checked":""}`}>
          <span class="cpic" style="${c.pic?`background-image:url('${c.pic}')`:""}">${c.pic?"":"no picture"}</span><b>${esc(c.name)}</b></label>`;
        const own=s.crowd.filter(c=>!c.shared), shared=s.crowd.filter(c=>c.shared);
        return `<h4 aria-level="3" style="margin:4px 0 8px">Your characters <span class="note" id="crcount"></span></h4><div class="crgrid">${own.map(card).join("")||`<p class="note">No other characters yet.</p>`}</div>
          <h4 aria-level="3" style="margin:4px 0 8px">Always in the crowd</h4><div class="crgrid">${shared.map(card).join("")}</div>`})()}
    </section>
    <section id="s-upload">${sh("s-upload")}<p class="note">What a video's Upload panel suggests before you've saved any text for it.
      Videos with saved text keep it: these only fill what's empty. Title and description follow YouTube's limits.</p>
      <div class="sg">
      <label class="sl">Title pattern<input id="s_up_title_pattern" value="${esc(v.up_title_pattern)}" maxlength="100" placeholder="empty = just the title, e.g. {title} #shorts" spellcheck="false">
        <small><code>{title}</code> is the suggested title: the script's first line plus "(Roblox Story)", the words people search for. <span class="cc" data-cc="s_up_title_pattern" data-max="100"></span></small></label>
      <label class="sl">Description footer<textarea id="s_up_footer" rows="4" placeholder="Under the hook line in every description: your channel line, a credit, links">${esc(v.up_footer)}</textarea>
        <small>Added under the script's hook line, after a blank line. <span class="cc" data-cc="s_up_footer" data-max="4000"></span></small></label>
      <label class="sl">Hashtags<input id="s_up_hashtags" value="${esc(v.up_hashtags)}" placeholder="empty = #inthistown #storytime #robloxstory #roblox #robloxshorts #shorts" spellcheck="false">
        <small>The last line of the YouTube description. Each starts with #, separated by spaces; YouTube shows the first three above the title. 3-6 is plenty.</small></label>
      <label class="sl">Default tags<input id="s_up_tags" value="${esc(v.up_tags)}" placeholder="roblox, story, shorts" spellcheck="false">
        <small>YouTube's Tags box (Studio: Show more &gt; Tags): plain words separated by commas, no #. Added before the keywords taken from the script's first line. <span class="cc" data-cc="s_up_tags" data-max="500"></span></small></label>
      <label class="sl" ${tiktok?"":"style=\"display:none\""}>TikTok hashtags<input id="s_up_tiktok_hashtags" value="${esc(v.up_tiktok_hashtags)}" placeholder="#roblox #story #fyp" spellcheck="false">
        <small>Under the hook line in the TikTok caption (TikTok has no title). Each starts with #, separated by spaces. Shown because you post to TikTok.</small></label>
      </div></section>
    <section id="s-level">${sh("s-level")}<div class="lvls">
      <p class="note">Your level chooses how the assistant talks <b>and</b> which decisions are yours. The checks underneath are the same at every level: a beginner skips decisions, never checks. A video keeps the level it was started at.</p>
      <label class="sr"><input type="radio" name="s_level" value="beginner" ${v.level==="beginner"?"checked":""}><span><b>Beginner</b><small>Plain words and defaults. You OK the script, a 10-second voice sample, new characters and sets, and the final video; the reviewer checks the storyboard for you.</small></span></label>
      <label class="sr"><input type="radio" name="s_level" value="intermediate" ${v.level==="intermediate"?"checked":""}><span><b>Intermediate</b><small>Plain words, but you see the choices (voice, length, who plays whom). You OK the script, voice, storyboard and final, plus the cast and sets when something new was built.</small></span></label>
      <label class="sr"><input type="radio" name="s_level" value="advanced" ${v.level==="advanced"?"checked":""}><span><b>Advanced</b><small>Short and technical: commands, files and plan.json. Every stop and the full pre-production package, or the quick path when you say "just make it".</small></span></label>
    </div></section>
    <section id="s-labs">${sh("s-labs")}<p class="note">New features that haven't proven themselves on a real video yet, marked
      <span class="labtag" aria-hidden="true">\u{1F9EA}</span> wherever they show up. Each switch saves as soon as you click it. Off hides the feature's buttons and sections,
      and its commands say it's off; nothing it saved is deleted, so turning it back on brings it all back.</p><div class="sg">
      ${(s.labs||[]).map(x=>`<label class="sl"><span><input type="checkbox" data-lab="${esc(x.key)}" ${x.on?"checked":""}> ${esc(x.name)} ${labBadge(x.key)}${x.why==="in use"
          ?` <span class="tag" title="Not chosen yet: on because this computer already has its data">on: you already use it</span>`:""}</span>
        <small>${esc(x.what)}</small></label>`).join("")||`<p class="note">Nothing experimental right now.</p>`}
      </div><p class="note" id="lbmsg" role="status" style="margin:6px 0 0"></p></section>
    <section id="s-updates">${sh("s-updates")}<div id="updates"></div></section>
    <section id="s-keys">${sh("s-keys")}<p class="note">Keys live in <code>keys.env</code> next to <code>settings.json</code>. Open that file to add or change one
      (<code>keys.example.env</code> shows the format). The dashboard only says whether each one is there.</p>
      <div class="keys">${s.keys.map(k=>`<div class="krow"><span>${esc(k.label)} <code>${esc(k.name)}</code></span>${k.set?`<span class="tag okt">${ic("check",12)} set</span>`:`<span class="tag">not set</span>`}</div>`).join("")}</div></section>
    <div class="savebar" id="savebar"><button id="ssave" disabled>Save</button> <button id="sreset" class="ghost" disabled>Undo changes</button> <span id="smsg" class="note" role="status"></span></div></div></div></div>`;
  const snav=[...document.querySelectorAll(".snav a")];
  const pick=k=>{sTab=k; localStorage.setItem("settingsTab",k);
    if(k==="updates") showUpdates($("#updates"));
    snav.forEach(a=>{const on=a.dataset.to==="s-"+k; a.classList.toggle("on",on); a.setAttribute("aria-selected",on)});
    document.querySelectorAll(".smain>section").forEach(x=>x.hidden=x.id!=="s-"+k); $("#main").scrollTop=0;
    const a=document.querySelector(".snav a.on"); if(a) a.scrollIntoView({block:"nearest",inline:"nearest"})};   // the phone's tab strip
  // a click swaps the tab in place (no reload, so unsaved changes stay) and keeps the address in step
  snav.forEach(a=>a.onclick=e=>{e.preventDefault(); pick(a.dataset.to.slice(2)); history.replaceState(null,"","#@settings/"+sTab)});
  pick(sTab);
  // stability / style: ElevenLabs voice settings (ypv6wbr4mt-a11y's fork)
  const ids=["provider","speed","pitch","stability","style","edge_voice","kokoro_voice","elevenlabs_voice","music","render_jobs","blender",
    "caption_color","watermark","gpu_backend","platforms","loudness","crowd_extras","up_title_pattern","up_footer","up_tags","up_hashtags","up_tiktok_hashtags"];
  const all=[...ids,"level","captions","clear","music_db"];
  const val=k=>k==="level"||k==="captions"?document.querySelector(`input[name=s_${k}]:checked`).value
    :k==="clear"?String($("#s_clear").checked):k==="music_db"?($("#s_mdb_off").checked?"off":$("#s_mdb_n").value):$("#s_"+k).value;
  const orig=Object.fromEntries(all.map(k=>[k,k==="music_db"?(mdbOff?"off":String(v.music_db??21)):String(v[k]??"")]));
  const changed=()=>Object.fromEntries(all.filter(k=>{const a=val(k),b=orig[k];
    return ["speed","pitch","stability","style","render_jobs"].includes(k)?+a!==+b:a!==b}).map(k=>[k,val(k)]));
  const refresh=()=>{
    $("#sv_speed").textContent="x"+(+$("#s_speed").value).toFixed(2); $("#sv_pitch").textContent="x"+(+$("#s_pitch").value).toFixed(2);
    $("#sv_stability").textContent=(+$("#s_stability").value).toFixed(2); $("#sv_style").textContent=(+$("#s_style").value).toFixed(2);
    $("#sv_jobs").textContent=$("#s_render_jobs").value;
    const off=$("#s_mdb_off").checked; $("#s_mdb_n").disabled=off; $("#sv_mdb").textContent=off?"off":$("#s_mdb_n").value+" dB under";
    const cc=$("#s_caption_color").value; $("#sv_ccol").textContent=cc||"white";
    document.querySelectorAll("[data-cc]").forEach(x=>{const n=$("#"+x.dataset.cc).value.trim().length, m=+x.dataset.max;   // character counts
      x.innerHTML=`${n} of ${m}`+(n>m?` <b style="color:var(--bad)">too long</b>`:"")});
    document.querySelectorAll(".capopt").forEach(l=>l.classList.toggle("on",l.querySelector("input").checked));
    const crs=[...document.querySelectorAll("[data-crowd]")];          // Crowd: the ticks are the hidden field's list
    $("#s_crowd_extras").value=crs.filter(x=>x.checked).map(x=>x.dataset.crowd).sort().join(",");
    crs.forEach(x=>x.closest(".crw").classList.toggle("on",x.checked));
    const nc=crs.filter(x=>x.checked).length; $("#crcount").textContent=crs.length?`${nc} of ${crs.length} in the crowd`:"";
    capPics();
    const p=$("#s_provider").value, n=$("#provnote");
    n.innerHTML=p==="elevenlabs"&&!key("ELEVENLABS_API_KEY").set?`<b style="color:var(--accent)">No ElevenLabs key in keys.env yet</b>, so the free voices will be used until you add one.`
      :p==="kokoro"&&!s.kokoro_ready?`The first voice made with Kokoro downloads its model once (about 340 MB).`:"";
    // only the picked voice maker's rows: the others keep their values, they're just out of the way
    s.providers.forEach(q=>$("#s_"+q+"_voice").closest("label").style.display=q===p?"":"none");
    ["stability","style"].forEach(q=>$("#s_"+q).closest("label").style.display=p==="elevenlabs"?"":"none");
    $("#s_up_tiktok_hashtags").closest("label").style.display=$("#s_platforms").value.includes("tiktok")?"":"none";   // follows Where you post
    const ch=changed(), c=Object.keys(ch).length; $("#ssave").disabled=$("#sreset").disabled=!c;
    const dirty=new Set(Object.keys(ch).map(k=>{const el=k==="level"||k==="captions"?document.querySelector(`input[name=s_${k}]`):$(k==="music_db"?"#s_mdb_n":"#s_"+k);
      return el&&el.closest("section")?.id}));
    snav.forEach(a=>a.classList.toggle("dirty",dirty.has(a.dataset.to)));
    $("#smsg").textContent=c?`${c} unsaved change${c>1?"s":""}`:""; $("#savebar").classList.toggle("dirty",!!c);
  };
  let capKey="", capT=null;                  // the caption pictures follow the colour and watermark (a short wait while typing)
  function capPics(){
    const q=`color=${encodeURIComponent($("#s_caption_color").value)}&mark=${encodeURIComponent($("#s_watermark").value.trim())}`;
    if(q===capKey) return; const first=!capKey; capKey=q; clearTimeout(capT);
    capT=setTimeout(()=>document.querySelectorAll("img[data-cap]").forEach(im=>im.src=`/api/caption-preview?mode=${im.dataset.cap}&${q}`),first?0:350);
  }
  $("#s_ccol_pick").addEventListener("input",e=>{$("#s_caption_color").value=e.target.value.toUpperCase(); refresh()});
  $("#s_ccol_white").onclick=()=>{$("#s_caption_color").value=""; $("#s_ccol_pick").value="#ffffff"; refresh()};
  $("#main").querySelectorAll("input,select,textarea").forEach(el=>el.addEventListener("input",refresh));
  $("#main").querySelectorAll("input[type=checkbox]").forEach(el=>el.addEventListener("change",refresh));
  $("#main").querySelectorAll("input[type=radio]").forEach(el=>el.addEventListener("change",refresh));
  $("#main").querySelectorAll("[data-pick]").forEach(a=>a.onclick=e=>{e.preventDefault(); $("#s_"+a.dataset.pick+"_voice").value=a.dataset.v; refresh()});
  $("#sreset").onclick=()=>showSettings(sTab);
  document.querySelectorAll("[data-theme]").forEach(b=>b.onclick=async()=>{
    const t=b.dataset.theme, was=document.body.dataset.pref||document.body.dataset.look, msg=$("#thmsg");
    if(b.dataset.left){msg.innerHTML=`${ic("lock",13)} Not earned yet: ${esc(b.dataset.left)}.`; return}
    const wear=k=>{document.body.dataset.pref=k; document.body.dataset.look=lookOf(k);};
    wear(t); document.querySelectorAll("[data-theme]").forEach(x=>x.classList.toggle("on",x===b));
    let r; try{r=await (await fetch("/api/settings",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},
      body:JSON.stringify({theme:t})})).json()}catch(e){r={error:String(e)}}
    if(r.error){wear(was); document.querySelectorAll("[data-theme]").forEach(x=>x.classList.toggle("on",x.dataset.theme===was));
      msg.innerHTML=`<b style="color:var(--bad)">Not saved: ${esc(r.error)}</b>`; return}
    msg.innerHTML=`<span style="color:var(--ok)">${ic("check",13)} Saved.</span>`});
  // Golden Lantern's switch and chime and the Getting started card: saved straight away like the theme;
  // the first two are put on <body> so pages follow
  const FLAG_ATTR={gamify:"gamify",unlock_sound:"chime"};
  document.querySelectorAll("[data-flag]").forEach(cb=>cb.addEventListener("change",async()=>{
    const k=cb.dataset.flag, on=cb.checked, msg=$("#flmsg");
    let r; try{r=await (await fetch("/api/settings",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},
      body:JSON.stringify({[k]:on})})).json()}catch(err){r={error:String(err)}}
    if(r.error){cb.checked=!on; msg.innerHTML=`<b style="color:var(--bad)">Not saved: ${esc(r.error)}</b>`; return}
    if(FLAG_ATTR[k]) document.body.dataset[FLAG_ATTR[k]]=on?"on":"off";
    msg.innerHTML=`<span style="color:var(--ok)">${ic("check",13)} Saved.</span>`}));
  // Labs (#107): saved straight away; <body data-labs-off> follows, so the pages hide or show the feature
  document.querySelectorAll("[data-lab]").forEach(cb=>cb.addEventListener("change",async()=>{
    const k=cb.dataset.lab, on=cb.checked, msg=$("#lbmsg");
    let r; try{const q=await fetch("/api/settings",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},
      body:JSON.stringify({labs:{[k]:on}})}); r=q.ok?await q.json():{error:await q.text()}}catch(err){r={error:String(err)}}
    if(r.error){cb.checked=!on; msg.innerHTML=`<b style="color:var(--bad)">Not saved: ${esc(r.error)}</b>`; return}
    document.body.dataset.labsOff=(r.labs||[]).filter(x=>!x.on).map(x=>x.key).join(" ");
    const t=cb.closest("label").querySelector(".tag"); if(t) t.remove();       // a choice now, not "already use it"
    const nm=(r.labs||[]).find(x=>x.key===k)?.name||k;
    msg.innerHTML=`<span style="color:var(--ok)">${ic("check",13)} Saved: ${esc(nm)} ${on?"on":"off"}.</span>`}));
  $("#ssave").onclick=async()=>{
    const body=changed(); ["speed","pitch","stability","style"].forEach(k=>k in body&&(body[k]=+body[k])); if("render_jobs" in body) body.render_jobs=+body.render_jobs;
    if("clear" in body) body.clear=body.clear==="true";
    const UPK=["title_pattern","footer","tags","hashtags","tiktok_hashtags"];      // the Upload text fields go as one "upload" object
    if(UPK.some(k=>"up_"+k in body)){body.upload=Object.fromEntries(UPK.map(k=>[k,$("#s_up_"+k).value])); UPK.forEach(k=>delete body["up_"+k])}
    const r=await (await fetch("/api/settings",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)})).json();
    if(r.error){$("#smsg").innerHTML=`<b style="color:var(--bad)">Not saved: ${esc(r.error)}</b>`; return}
    if(body.level) document.body.dataset.level=body.level;        // the video page follows it straight away (#41)
    await showSettings(sTab); $("#smsg").innerHTML=`<b style="color:var(--ok)">Saved.</b>`;
  };
  refresh();
}

export {showSettings};
