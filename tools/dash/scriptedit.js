// Edit a video's script.txt in the page (#34): Save writes it (the old one kept as script.prev.txt), runs
// scriptcheck, and warns that a voice or a plan made from the old words is now out of step. POST /api/script/<name>
// (dashboard.py save_script). Its own module so the script lab (#32) can use the same editor.

import {esc, ic} from "./core.js";

// The script box's buttons, under the read-only script. v: the video ({name, script, script_mtime, build, vsettings}).
function scriptEditHtml(v){
  return `<p class="vrow" style="margin-top:8px"><button class="sm ghost" id="sedit">${ic("pencil",13)} ${v.script?"Edit the script":"Write the script"}</button></p>
    <div id="sedbox" hidden>
      <textarea id="sedtext" rows="12" spellcheck="true" aria-label="script.txt" style="width:100%;max-width:760px;font-size:15px;line-height:1.6"></textarea>
      <p class="note" id="sedwarn"></p>
      <p class="vrow"><button class="sm" id="sedsave">${ic("check",13)} Save and check</button>
        <button class="sm ghost" id="sedcancel">Cancel</button> <span id="sedmsg" role="status"></span></p></div>`;
}

// onSaved(result) runs after a save (the page reloads its sections there).
function wireScriptEdit(v, onSaved){
  const btn=document.getElementById("sedit"), box=document.getElementById("sedbox"); if(!btn||!box) return;
  const ta=document.getElementById("sedtext"), msg=document.getElementById("sedmsg"), warn=document.getElementById("sedwarn");
  const voiced=!!(v.build&&v.build.has_voice), planned=!!v.vsettings;
  const warnText=()=>[
    voiced?`<b>This video already has a voice</b>, made from the old words: a changed script needs a new one (Script &amp; voice &gt; <b>Make the voice again &gt; Start over</b>), and the captions follow the new voice.`:"",
    planned?`<b>plan.json</b> still has the old lines in its beats: a changed line needs its beat staged again (ask the assistant, or the stager).`:""
  ].filter(Boolean).join(" ");
  btn.onclick=()=>{
    ta.value=v.script||""; box.hidden=false; btn.hidden=true; msg.textContent="";
    warn.innerHTML=warnText()||"Save writes script.txt and runs the script check on it.";
    ta.focus();
  };
  document.getElementById("sedcancel").onclick=()=>{
    if(ta.value!==(v.script||"")&&!confirm("Throw away your changes to the script?")) return;
    box.hidden=true; btn.hidden=false;
  };
  document.getElementById("sedsave").onclick=async()=>{
    const text=ta.value;
    if(!text.trim()){msg.innerHTML=`<b style="color:var(--bad)">The script is empty.</b>`; return}
    if(text.trim()===(v.script||"").trim()){box.hidden=true; btn.hidden=false; return}
    if((voiced||planned)&&!confirm(`Save the new script for "${v.name}"?\n\n${warnText().replace(/<[^>]+>/g,"").replace(/&gt;/g,">").replace(/&amp;/g,"&")}\n\nThe old script is kept as script.prev.txt.`)) return;
    const b=document.getElementById("sedsave"); b.disabled=true; msg.textContent="Saving and checking...";
    let r;
    try{r=await (await fetch("/api/script/"+encodeURIComponent(v.name),{method:"POST",
      headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify({text,mtime:v.script_mtime})})).json()}
    catch(e){r={error:String(e)}}
    b.disabled=false;
    if(r.error){msg.innerHTML=`<b style="color:var(--bad)">${esc(r.error)}</b>`; return}
    if(onSaved) onSaved(r);
  };
}

export {scriptEditHtml, wireScriptEdit};
