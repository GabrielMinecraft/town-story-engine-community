// Help and version: the rail's Help button opens a box with the guides and which engine this is; a small
// version line sits under Settings. GET /api/version (tools/dashboard.py version_info()) only reads local git:
// "an update is waiting" means the upstream the user last fetched is ahead, and nothing is ever fetched from here.

import {$, esc} from "./core.js";
import {dialog} from "./dialog.js";

let V=null;
let U=null; // update status from /api/update (local) or /api/update/check (fetch)
const GUIDES=[["START_HERE.md","Start here","what to install and your first video"],["TUTORIAL.md","Tutorial","a whole video, step by step"],
  ["README.md","README","what the engine does and every command"],["CLAUDE.md","Project guide","the workflow, house style and file map"]];
function noteLines(s){
  s=U&&U.notes||[];
  return s.length?`<div style="margin-top:8px"><b>Release notes</b>${s.map(n=>`<div style="margin-top:6px"><b>${esc(n.title||"")}</b><pre style="white-space:pre-wrap;margin:4px 0 0">${esc((n.body||"").trim()).slice(0,1200)}</pre></div>`).join("")}</div>`:"";
}
function commitLines(){
  const c=(U&&U.commits)||[];
  if(!c.length) return "";
  return `<div style="margin-top:8px"><b>What's new</b><ul>${c.slice(0,12).map(x=>`<li><code>${esc(x.commit||"")}</code> ${esc(x.subject||"")}</li>`).join("")}${c.length>12?`<li>... and ${c.length-12} more</li>`:""}</ul></div>`;
}
function updateBox(){
  const behind=U&&typeof U.behind==="number"?U.behind:(V&&V.behind)||0;
  const git=!U||U.git!==false;
  const status=U&&U.fetch&&U.fetch.ran?(U.fetch.ok?"Checked GitHub just now.":"Could not check GitHub: "+esc(U.fetch.error||"unknown error")):"This only checks what this computer already knows, unless you click Check for updates.";
  let action="";
  if(git){
    if(U&&U.behind>0){
      action=`<p style="margin:8px 0 0"><button class="sm" id="updapply">Back up and update now</button> <span class="note">Makes a backup first, then runs <code>git pull --ff-only</code> and <code>setup_check.py --fix</code>.</span></p>`;
    } else if(U&&U.fetch&&U.fetch.ran&&U.fetch.ok){
      action=`<p style="margin:8px 0 0" class="note">Already up to date.</p>`;
    }
  } else {
    action=`<p style="margin:8px 0 0" class="note">This copy is not a git install. Download the newest release and copy the new engine files over this folder, but keep <code>my-notes/</code>, <code>settings.json</code>, <code>keys.env</code> and <code>bounce/clips/</code>.</p>
      ${U&&U.web?`<p style="margin:8px 0 0"><a href="${esc(U.web+"/releases/latest")}" target="_blank" rel="noopener noreferrer">Open the latest release</a></p>`:""}
      <p style="margin:8px 0 0"><button class="sm ghost" id="updbackup">Make a backup</button> <span class="note">Copies your notes/settings/video project files to a safe zip. It doesn't change or delete anything.</span></p>`;
  }
  const dirty=(U&&U.dirty_blocking&&U.dirty_blocking.length)?`<p style="margin:8px 0 0;color:var(--warn)"><b>Local engine changes found.</b> Auto-update will stop before pulling so nothing is overwritten.</p>`:"";
  return `<div style="margin-top:10px;padding-top:10px;border-top:1px solid var(--border)">
    <p style="margin:0"><b>Update</b></p>
    <p class="note" style="margin:6px 0 0">${status} ${behind?`<b style="color:var(--warn)">${behind} newer commit${behind===1?"":"s"} may be waiting.</b>`:""}</p>
    ${dirty}${commitLines()}${noteLines()}
    <p style="margin:8px 0 0"><button class="sm ghost" id="updcheck">Check for updates</button></p>
    ${action}
    <div id="updmsg" class="note" style="margin-top:8px"></div>
  </div>`;
}
function body(){
  const web=(U&&U.web)||(V&&V.web), ref=web?`${web}/blob/HEAD/`:"";
  const ver=!V?"":V.commit?`Engine version <b>${esc(V.commit)}</b>${V.date?` from ${esc(V.date)}`:""}${V.version?` (${esc(V.version)})`:""}.`
    :V.version?`Engine version ${esc(V.version)}.`:"No version found (no git and no VERSION file).";
  const up=V&&V.behind?`<p style="margin:8px 0 0"><b style="color:var(--warn)">An update is waiting:</b> ${V.behind} newer commit${V.behind===1?"":"s"}
    on GitHub (as of your last fetch). ${U&&U.git===false?"See the Update section below.":"Use Update below, or ask the assistant to update."} Your notes, settings and videos aren't touched.</p>`:"";
  return `<p class="note" style="margin:0">The guides are in the engine's folder; ${web?"these open them on GitHub.":"open them from there."}</p>
    <ul>${GUIDES.map(([f,n,d])=>`<li>${web?`<a href="${esc(ref+f)}" target="_blank" rel="noopener noreferrer">${esc(n)}</a>`:`<b>${esc(n)}</b> (<code>${esc(f)}</code>)`}: ${esc(d)}</li>`).join("")}
      ${web?`<li><a href="${esc(web)}" target="_blank" rel="noopener noreferrer">The GitHub page</a>: issues, the roadmap and new versions</li>`:""}</ul>
    <p class="note" style="margin:6px 0 0">Stuck? Ask the assistant in plain words; it can run every step for you. Keyboard shortcuts: press <kbd>?</kbd>.</p>
    <div class="hv">${ver}${up}</div>${updateBox()}`;
}
async function post(url, body){
  const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json","X-Dashboard":"1"},body:JSON.stringify(body||{})});
  return r.json();
}
function bind(){
  const msg=$("#updmsg");
  const check=$("#updcheck");
  if(check) check.onclick=async()=>{ check.disabled=true; if(msg) msg.textContent="Checking GitHub..."; try{U=await post("/api/update/check",{});}catch(e){if(msg) msg.textContent="Could not check: "+e;} $("#helpbody").innerHTML=body(); bind(); };
  const apply=$("#updapply");
  if(apply) apply.onclick=async()=>{
    if(!confirm("Make a backup and update the engine now?\n\nThis will run git pull --ff-only and setup_check.py --fix. It will NOT touch my-notes, settings.json, keys.env, or your videos.")) return;
    apply.disabled=true; if(msg) msg.textContent="Making a backup and updating... this can take a few minutes.";
    try{const r=await post("/api/update/apply",{confirm:true}); if(r && r.ok && r.updated){ if(msg) msg.innerHTML=`Updated. Backup: <code>${esc((r.backup&&r.backup.path)||"")}</code>. Restart the dashboard to use the new version.`; U=await post("/api/update/check",{}).catch(()=>U); $("#helpbody").innerHTML=body(); bind(); return; }
      if(r && r.ok && !r.updated){ if(msg) msg.textContent=r.message||"Already up to date."; }
      else { if(msg) msg.textContent=(r&&(r.error||r.message))||"Update failed."; if(r&&r.backup) msg.innerHTML+=` Backup: <code>${esc(r.backup.path||"")}</code>`; }
    }catch(e){ if(msg) msg.textContent="Update failed: "+e; }
    apply.disabled=false;
  };
  const backup=$("#updbackup");
  if(backup) backup.onclick=async()=>{ backup.disabled=true; if(msg) msg.textContent="Making a backup..."; try{const r=await post("/api/update/apply",{confirm:true}); if(r&&r.backup){ if(msg) msg.innerHTML=`Backup saved: <code>${esc(r.backup.path||"")}</code>. ${esc(r.message||"")}`; } else if(msg) msg.textContent=(r&&(r.error||r.message))||"Could not make backup."; }catch(e){ if(msg) msg.textContent="Could not make backup: "+e; } backup.disabled=false; };
}
// a dialog (tools/dash/dialog.js): focus in, Tab kept inside, Esc closes, focus back to the Help button
const help=dialog($("#help"),{box:$("#help>div"),labelledby:"helph",focus:"#helpclose",back:()=>$("#helpbtn")});
$("#helpbtn").onclick=async()=>{ $("#helpbody").innerHTML=body(); help.open(); bind();
  if(!U){ try{U=await (await fetch("/api/update")).json(); $("#helpbody").innerHTML=body(); bind();}catch(e){} }
};
$("#helpclose").onclick=()=>help.close();
$("#help").onclick=e=>{if(e.target.id==="help") help.close()};
fetch("/api/version").then(r=>r.ok?r.json():null).then(v=>{
  if(!v) return; V=v;
  $("#ver").textContent=v.commit?`${v.commit}${v.date?" · "+v.date:""}`:v.version||"";
  $("#ver").title="The engine's version"+(v.behind?`: ${v.behind} newer on GitHub (as of your last fetch)`:"");
  $("#helpbtn").classList.toggle("up",!!v.behind);
}).catch(()=>{});
