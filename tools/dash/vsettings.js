// The video page's Video settings box (#34): this video's own captions, caption colour, watermark, music, music
// level, loudness, highlighted words and outfits, written to its plan.json (tools/dashsrv/prefs.py save_video_settings). Each
// field shows the default it falls back to (Settings); Default takes the field out of plan.json again. Save sends
// only what changed; the old plan.json is kept, and "Undo last save" (shared with the stage editor) takes it back.

import {esc, ic} from "./core.js";

const CAP={word:"One word at a time",group:"2-4 words at a time",caps_top:"Capitals at the top",lower_mid:"Lower in the frame"};
const MUS={library:"A track from your music folder",upbeat:"Upbeat synth, made to its length",bed:"Soft synth bed",musicbox:"Music box",off:"No music"};
const LOUD={standard:"Standard (even)",dynamic:"Dynamic (whispers stay quiet)"};
const WEAR=[["scarf","Scarf",1],["hat","Hat",1],["boots","Boots",0],["skates","Skates",0]];
const trackName=t=>t.replace(/^assets\/music\//,"");
const capWord=v=>CAP[v]||v, musWord=v=>MUS[v]||trackName(v);
const colWord=v=>v?v:"white", markWord=v=>v?`"${v}"`:"none", dbWord=v=>String(v).toLowerCase()==="off"?"no music":`${v} dB under the voice`;

function opt(val,label,cur){return `<option value="${esc(val)}"${String(cur)===String(val)?" selected":""}>${esc(label)}</option>`}

function vsettingsHtml(v){
  const X=v.vsettings; if(!X) return "";
  if(X.error) return `<section id="s-vset"><h3 aria-level="2">Video settings</h3><p class="note">${esc(X.error)}</p></section>`;
  const val=X.values, def=X.defaults, set=k=>val[k]!==null&&val[k]!==undefined;
  // the option that's picked now: "" = Default; the colour, watermark and level have a "type one in" option
  const cur={captions:set("captions")?val.captions:"",music:set("music")?val.music:"",loudness:set("loudness")?val.loudness:"",
    caption_color:!set("caption_color")?"":val.caption_color===""?"white":"custom",
    watermark:!set("watermark")?"":val.watermark===""?"none":"text",
    music_db:!set("music_db")?"":String(val.music_db).toLowerCase()==="off"?"off":"level"};
  const sel=(k,choices,word)=>`<select id="vs-${k}">${opt("",`Default: ${word(def[k])}`,cur[k])}${choices.map(([c,l])=>opt(c,l,cur[k])).join("")}</select>`;
  const hl=X.highlights, roles=Object.keys(X.outfit);
  const nSet=Object.keys(val).filter(set).length+(hl.gold.length||hl.red.length?1:0)+(roles.some(r=>X.outfit[r].length)?1:0);
  const wearRow=r=>{const items=X.outfit[r],has=k=>items.find(i=>i.split(":")[0]===k);
    return `<tr><th scope="row">${esc(r)}</th>${WEAR.map(([k,l,col])=>{const it=has(k),c=it&&it.split(":")[1];
      return `<td><label><input type="checkbox" data-wear="${esc(r)}" value="${k}"${it?" checked":""}> ${l}</label>${col?` <input type="color" data-wearcol="${esc(r)}:${k}" value="${esc(c||(k==="scarf"?"#d7263d":"#2f6fb0"))}" aria-label="${esc(r)}'s ${l} colour">`:""}</td>`}).join("")}</tr>`};
  return `<section id="s-vset"><details${nSet?" open":""}><summary><b>Video settings</b> <span class="note" style="margin:0">${nSet?`${nSet} set for this video`:"all from Settings"}: captions, music, highlights, outfits</span></summary>
    <p class="note">Choices for this video only, saved in its <code>plan.json</code>. <b>Default</b> uses Settings (the default is shown).
      Captions, highlights and the sound show after <b>Captions &amp; mix again</b>; outfits need a new preview.</p>
    <div class="vsgrid">
      <label for="vs-captions">Captions</label><div>${sel("captions",Object.entries(CAP),capWord)}</div>
      <label for="vs-caption_color">Caption colour</label><div>${sel("caption_color",[["white","White"],["custom","Colour:"]],colWord)}
        <input type="color" id="vs-cc" value="${esc(set("caption_color")&&val.caption_color?val.caption_color:"#FFE600")}" aria-label="caption colour"></div>
      <label for="vs-watermark">Watermark</label><div>${sel("watermark",[["none","None"],["text","Text:"]],markWord)}
        <input type="text" id="vs-wm" maxlength="40" value="${esc(set("watermark")?val.watermark:def.watermark)}" placeholder="@yourchannel" aria-label="watermark text" style="width:12em"></div>
      <label for="vs-music">Music</label><div>${X.own_music.length?`<span class="note" style="margin:0">its own <code>audio/${esc(X.own_music[0])}</code> plays (it always wins at the start); this applies if it's removed.</span><br>`:""}
        ${sel("music",[...Object.entries(MUS),...X.tracks.map(t=>[t,trackName(t)])],musWord)}
        ${(X.music_changes||[]).length?`<br><span class="note" style="margin:0">${ic("music",12)} Changes in ${X.music_changes.map(c=>`beat ${c.beat} (${esc(musWord(c.to).toLowerCase())}${c.fade===0?", a hard cut":""})`).join(", ")}: this is the music until the first change. The beats' <code>"music"</code> keys in plan.json set them.</span>`:""}</div>
      <label for="vs-music_db">Music level</label><div>${sel("music_db",[["off","No music"],["level","dB under the voice:"]],dbWord)}
        <input type="number" id="vs-db" min="6" max="40" step="1" value="${esc(set("music_db")&&String(val.music_db).toLowerCase()!=="off"?val.music_db:(String(def.music_db).toLowerCase()==="off"?21:def.music_db))}" aria-label="music level in dB" style="width:5em"></div>
      <label for="vs-loudness">Loudness</label><div>${sel("loudness",Object.entries(LOUD),v=>LOUD[v]||v)}</div>
      <label for="vs-gold">Gold words</label><div><input type="text" id="vs-gold" value="${esc(hl.gold.join(", "))}" placeholder="the rule word, a name" style="width:100%;max-width:28em" aria-describedby="vs-hlh"></div>
      <label for="vs-red">Red words</label><div><input type="text" id="vs-red" value="${esc(hl.red.join(", "))}" placeholder="danger, never" style="width:100%;max-width:28em" aria-describedby="vs-hlh">
        <small class="note" id="vs-hlh" style="display:block;margin:2px 0 0">Those words in capitals, gold or red, wherever they're said. Separate them with commas.</small><span id="vs-hlwarn" class="note" style="color:var(--warn)"></span></div>
    </div>
    ${roles.length?`<details class="vsout"${roles.some(r=>X.outfit[r].length)?" open":""}><summary>Outfits <span class="note" style="margin:0">worn the whole video</span></summary>
      <table class="vswear"><tbody>${roles.map(wearRow).join("")}</tbody></table>
      ${X.other_outfit.length?`<p class="note">Also in plan.json, for people not in the cast: ${esc(X.other_outfit.join(", "))} (left as they are).</p>`:""}
      <p class="note">A beat's own <code>"outfit"</code> in plan.json still adds to these.</p></details>`:""}
    <p class="vrow"><button class="sm" id="vssave">${ic("check",13)} Save</button>
      ${X.undo?`<button class="sm ghost" id="vsundo" title="${esc(X.undo.what==="settings"?"Put plan.json back as it was before the last Video settings save":`The last save to plan.json was the staging of beat ${X.undo.beat}: this undoes that`)}">${ic("redo",13)} Undo last save${X.undo.what==="settings"?"":` (beat ${esc(X.undo.beat)} staging)`}</button>`:""}
      <span id="vsmsg" role="status"></span></p></details></section>`;
}

const listOf=s=>s.split(/[\s,]+/).map(w=>w.trim().toLowerCase()).filter(Boolean);

// What the form says now, as plan.json values (null = the default).
function formValues(X){
  const g=id=>document.getElementById(id), sv=k=>g("vs-"+k).value;
  const out={captions:sv("captions")||null,loudness:sv("loudness")||null,music:sv("music")||null};
  const cc=sv("caption_color"); out.caption_color=cc===""?null:cc==="white"?"":g("vs-cc").value.toUpperCase();
  const wm=sv("watermark"); out.watermark=wm===""?null:wm==="none"?"":g("vs-wm").value.trim();
  const db=sv("music_db"); out.music_db=db===""?null:db==="off"?"off":+g("vs-db").value;
  const gold=listOf(g("vs-gold").value), red=listOf(g("vs-red").value);
  out.highlights=gold.length||red.length?{gold,red}:null;
  if(Object.keys(X.outfit).length){
    const o={};
    Object.keys(X.outfit).forEach(r=>{
      const items=[...document.querySelectorAll(`[data-wear="${CSS.escape(r)}"]`)].filter(c=>c.checked).map(c=>{
        const col=document.querySelector(`[data-wearcol="${CSS.escape(r)}:${c.value}"]`);
        return col?`${c.value}:${col.value.toUpperCase()}`:c.value;});
      if(items.length) o[r]=items;
    });
    out.outfit=o;
  }
  return out;
}
function savedValues(X){
  const v=X.values,o={};
  Object.keys(X.outfit).forEach(r=>{if(X.outfit[r].length) o[r]=X.outfit[r].map(i=>i.toUpperCase().replace(/^([A-Z]+)/,m=>m.toLowerCase()))});
  return {captions:v.captions??null,loudness:v.loudness??null,music:v.music??null,caption_color:v.caption_color==null?null:String(v.caption_color).toUpperCase(),
    watermark:v.watermark??null,music_db:v.music_db==null?null:String(v.music_db).toLowerCase()==="off"?"off":+v.music_db,
    highlights:X.highlights.gold.length||X.highlights.red.length?{gold:X.highlights.gold,red:X.highlights.red}:null,
    ...(Object.keys(X.outfit).length?{outfit:o}:{})};
}

// onSaved(result) runs after a save or an undo: the page reloads (and can offer Captions & mix again).
function wireVsettings(v, onSaved){
  const X=v.vsettings, save=document.getElementById("vssave"); if(!X||X.error||!save) return;
  const msg=document.getElementById("vsmsg"), g=id=>document.getElementById(id);
  const words=new Set(X.words||[]);
  const hlCheck=()=>{const w=document.getElementById("vs-hlwarn"); if(!w||!words.size) return;
    const miss=[...listOf(g("vs-gold").value),...listOf(g("vs-red").value)].filter(x=>!words.has(x));
    w.textContent=miss.length?`Not in the script's words: ${miss.join(", ")} (it only lights up words the voice says).`:""};
  const shown=()=>{                       // the colour, text and level boxes only when they're used
    g("vs-cc").hidden=g("vs-caption_color").value!=="custom"; g("vs-wm").hidden=g("vs-watermark").value!=="text";
    g("vs-db").hidden=g("vs-music_db").value!=="level";};
  ["vs-caption_color","vs-watermark","vs-music_db"].forEach(id=>g(id).addEventListener("change",shown)); shown();
  ["vs-gold","vs-red"].forEach(id=>g(id).addEventListener("input",hlCheck)); hlCheck();
  save.onclick=async()=>{
    const now=formValues(X), was=savedValues(X), set={};
    Object.keys(now).forEach(k=>{if(JSON.stringify(now[k])!==JSON.stringify(was[k])) set[k]=now[k]});
    if(!Object.keys(set).length){msg.textContent="Nothing changed."; return}
    if(set.music_db!=null&&set.music_db!=="off"&&!(set.music_db>=6&&set.music_db<=40)){msg.innerHTML=`<b style="color:var(--bad)">The music level is 6 to 40 dB under the voice.</b>`; return}
    save.disabled=true; msg.textContent="Saving...";
    let r;
    try{r=await (await fetch("/api/video-settings/"+encodeURIComponent(v.name),{method:"POST",
      headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify({set})})).json()}
    catch(e){r={error:String(e)}}
    save.disabled=false;
    if(r.error){msg.innerHTML=`<b style="color:var(--bad)">${esc(r.error)}</b>`; return}
    if(onSaved) onSaved(r);
  };
  const undo=document.getElementById("vsundo");
  if(undo) undo.onclick=async()=>{
    if(!confirm(X.undo.what==="settings"?"Undo the last Video settings save? plan.json goes back to how it was before it."
      :`The last save to plan.json was the staging of beat ${X.undo.beat}, not these settings. Undo that staging save?`)) return;
    undo.disabled=true;
    let r;
    try{r=await (await fetch("/api/video-settings/"+encodeURIComponent(v.name)+"/undo",{method:"POST",
      headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:"{}"})).json()}
    catch(e){r={error:String(e)}}
    undo.disabled=false;
    if(r.error){msg.innerHTML=`<b style="color:var(--bad)">${esc(r.error)}</b>`; return}
    if(onSaved) onSaved(Object.assign(r,{undone:true}));
  };
}

export {vsettingsHtml, wireVsettings};
