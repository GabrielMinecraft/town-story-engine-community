// Edit a video's script.txt in the page (#34): Save writes it (the old one kept as script.prev.txt), runs
// scriptcheck, and warns that a voice or a plan made from the old words is now out of step. POST /api/script/<name>
// (tools/dashsrv/prefs.py save_script). Its own module so the script lab (#32) can use the same editor.

import {esc, ic} from "./core.js";

// Save a video's script.txt (tools/dashsrv/prefs.py save_script); mtime = the file's time when it was loaded, so a newer
// change (the assistant, another tab) is never overwritten. Resolves to the server's answer, or {error}.
async function saveScript(name, text, mtime){
  try{return await (await fetch("/api/script/"+encodeURIComponent(name),{method:"POST",
    headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify({text,mtime})})).json()}
  catch(e){return {error:String(e)}}
}
// What a changed script leaves out of step, in words: a voice made from the old words, plan.json's beat lines.
function staleText(voiced, planned){
  return [
    voiced?`<b>This video already has a voice</b>, made from the old words: a changed script needs a new one (Script &amp; voice &gt; <b>Make the voice again &gt; Start over</b>), and the captions follow the new voice.`:"",
    planned?`<b>plan.json</b> still has the old lines in its beats: a changed line needs its beat staged again (ask the assistant, or the stager).`:""
  ].filter(Boolean).join(" ");
}
const plain=h=>h.replace(/<[^>]+>/g,"").replace(/&gt;/g,">").replace(/&amp;/g,"&");

// The script box's buttons, under the read-only script. v: the video ({name, script, script_mtime, build, vsettings}).
function scriptEditHtml(v){
  return `<p class="vrow" style="margin-top:8px"><button class="sm ghost" id="sedit">${ic("pencil",13)} ${v.script?"Edit the script":"Write the script"}</button>
      <a class="btn sm ghost" href="#@scriptlab/${encodeURIComponent(v.name)}" title="Rework it with the check updating as you type">${ic("bulb",13)} Open in the script lab</a></p>
    <div id="sedbox" hidden>
      <textarea id="sedtext" rows="12" spellcheck="true" aria-label="script.txt" style="width:100%;max-width:760px;font-size:.9375rem;line-height:1.6"></textarea>
      <p class="note" id="sedwarn"></p>
      <p class="vrow"><button class="sm" id="sedsave">${ic("check",13)} Save and check</button>
        <button class="sm ghost" id="sedcancel">Cancel</button> <span id="sedmsg" role="status"></span></p></div>`;
}

// onSaved(result) runs after a save (the page reloads its sections there).
function wireScriptEdit(v, onSaved){
  const btn=document.getElementById("sedit"), box=document.getElementById("sedbox"); if(!btn||!box) return;
  const ta=document.getElementById("sedtext"), msg=document.getElementById("sedmsg"), warn=document.getElementById("sedwarn");
  const voiced=!!(v.build&&v.build.has_voice), planned=!!v.vsettings;
  const warnText=()=>staleText(voiced,planned);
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
    if((voiced||planned)&&!confirm(`Save the new script for "${v.name}"?\n\n${plain(warnText())}\n\nThe old script is kept as script.prev.txt.`)) return;
    const b=document.getElementById("sedsave"); b.disabled=true; msg.textContent="Saving and checking...";
    const r=await saveScript(v.name,text,v.script_mtime);
    b.disabled=false;
    if(r.error){msg.innerHTML=`<b style="color:var(--bad)">${esc(r.error)}</b>`; return}
    if(onSaved) onSaved(r);
  };
}

export {scriptEditHtml, wireScriptEdit, saveScript, staleText, plain};
