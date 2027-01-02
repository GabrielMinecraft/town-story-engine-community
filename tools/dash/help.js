// Help and version: the rail's Help button opens a box with the guides and which engine this is; a small
// version line sits under Settings. GET /api/version (tools/dashsrv/health.py version_info()) only reads local git:
// "an update is waiting" means the upstream the user last fetched is ahead, and nothing is ever fetched from here.

import {$, esc} from "./core.js";
import {dialog} from "./dialog.js";

let V=null;
let srcChoice="main"; // zip installs: which source to update from ('main' or 'release')
let backupChoice=true; // saved preference; stays safe by default, including before the first status load
let isZip=false;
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
  if(U&&typeof U.git==="boolean") isZip=U.git===false; // remembered, so clearing U (source change) keeps the zip view
  const git=U?U.git!==false:!isZip;
  const backupLabel=backupChoice?"Back up and update now":git?"Update now (no personal backup)":"Update now (rollback backup only)";
  const ran=!!(U&&U.fetch&&U.fetch.ran), fok=ran&&U.fetch.ok;
  const offered=!!(U&&(U.can_pull||U.behind>0));
  const status=ran?(U.fetch.ok?"Checked GitHub just now.":"Could not check GitHub: "+esc(U.fetch.error||"unknown error")):"This only checks what this computer already knows, unless you click Check for updates.";
  let action="", banner="";
  if(!git){
    const web=(U&&U.web)||(V&&V.web)||"";
    if(fok&&U.error) banner=`<p style="margin:8px 0 0;color:var(--warn)"><b>${esc(U.error)}</b></p>`;
    else if(ran&&offered) banner=`<p style="margin:8px 0 0"><b style="color:var(--warn)">An update is waiting for the selected target.</b></p>`;
    const note=(t)=>`<p style="margin:8px 0 0" class="note">${t}</p>`;
    action=`<p style="margin:8px 0 0"><label for="updsrc">Update source</label> <select id="updsrc"><option value="main"${srcChoice==="main"?" selected":""}>Latest main snapshot (default)</option><option value="release"${srcChoice==="release"?" selected":""}>Latest release tag</option></select></p>`
      +note(`Zip update: downloads the selected source, ${backupChoice?"backs up your personal files and the files it replaces":"skips the personal backup but saves rollback copies of the files it replaces"} first, never overwrites existing files in <code>my-notes/</code>, <code>settings.json</code>, <code>keys.env</code> or your scripts in <code>scripts/</code>, never touches your videos or renders, never deletes files, then runs <code>setup_check.py --fix</code>. A release older than your installed version is refused, to protect you from a downgrade.`)
      +(web?`<p style="margin:8px 0 0"><a href="${esc(srcChoice==="release"?web+"/releases/latest":web)}" target="_blank" rel="noopener noreferrer">${srcChoice==="release"?"Open the latest release":"Open the GitHub page"}</a></p>`:"");
    if(fok&&!U.commit&&offered&&!U.error) action+=note("This zip install does not record its version yet, so I cannot tell if its files are older; updating replaces engine files with the target (keeping your personal files) and remembers the version.");
    if(fok&&U.error) {}
    else if(ran&&offered) action+=`<p style="margin:8px 0 0"><button class="sm" id="updapply">${backupLabel}</button></p>`;
    else if(fok) action+=note("Already up to date for this source.");
    else action+=note("Click Check for updates to see what is new for the selected source.");
  } else if(git){
    if(U&&U.behind>0){
      action=`<p style="margin:8px 0 0"><button class="sm" id="updapply">${backupLabel}</button> <span class="note">${backupChoice?"Makes a personal backup first, then runs":"Skips the personal backup and runs"} <code>git pull --ff-only</code> and <code>setup_check.py --fix</code>.</span></p>`;
    } else if(U&&U.fetch&&U.fetch.ran&&U.fetch.ok){
      action=`<p style="margin:8px 0 0" class="note">Already up to date.</p>`;
    }
  }
  const dirty=(U&&U.dirty_blocking&&U.dirty_blocking.length)?`<p style="margin:8px 0 0;color:var(--warn)"><b>Local engine changes found.</b> The update will stop before pulling so nothing is overwritten.</p>`:"";
  return `<div style="margin-top:10px;padding-top:10px;border-top:1px solid var(--border)">
    <p style="margin:0">${versionLine()}</p>
    <p class="note" style="margin:6px 0 0">${status} ${behind&&git?`<b style="color:var(--warn)">${behind} newer commit${behind===1?"":"s"} may be waiting.</b>`:""}</p>
    <p style="margin:8px 0 0"><label for="updbackup"><input type="checkbox" id="updbackup" ${backupChoice?"checked":""}> Back up personal files before updating</label></p>
    <p class="note" style="margin:4px 0 0">${backupChoice?"Recommended: save a copy of your notes, settings and small project files before each update.":"<b style=\"color:var(--warn)\">Personal backups are off.</b> No new personal snapshot will be made before an update. Existing backups are kept."} ZIP installs always save copies of replaced engine files for rollback.</p>
    ${banner}${dirty}${commitLines()}${noteLines()}
    <p style="margin:8px 0 0"><button class="sm ghost" id="updcheck">Check for updates</button></p>
    ${action}
    <div id="updmsg" role="status" class="note" style="margin-top:8px"></div>
  </div>`;
}
function versionLine(){
  return !V?"":V.commit?`Engine version <b>${esc(V.commit)}</b>${V.date?` from ${esc(V.date)}`:""}${V.version?` (${esc(V.version)})`:""}.`
    :V.version?`Engine version ${esc(V.version)}.`:"No version found (no git and no VERSION file).";
}
function body(){
  const web=V&&V.web, ref=web?`${web}/blob/HEAD/`:"";
  const up=V&&V.behind?`<p style="margin:8px 0 0"><b style="color:var(--warn)">An update is waiting:</b> ${V.behind} newer commit${V.behind===1?"":"s"}
    on GitHub (as of your last fetch).</p>`:"";
  return `<p class="note" style="margin:0">The guides are in the engine's folder; ${web?"these open them on GitHub.":"open them from there."}</p>
    <ul>${GUIDES.map(([f,n,d])=>`<li>${web?`<a href="${esc(ref+f)}" target="_blank" rel="noopener noreferrer">${esc(n)}</a>`:`<b>${esc(n)}</b> (<code>${esc(f)}</code>)`}: ${esc(d)}</li>`).join("")}
      ${web?`<li><a href="${esc(web)}" target="_blank" rel="noopener noreferrer">The GitHub page</a>: issues, the roadmap and new versions</li>`:""}</ul>
    <p class="note" style="margin:6px 0 0">Stuck? Ask the assistant in plain words; it can run every step for you. Keyboard shortcuts: press <kbd>?</kbd>.</p>
    <div class="help-about"><h4>About Town Story Engine</h4><p>${versionLine()}</p>
      <p>Make vertical story videos with Blender and Python. Built with contributions from the community.</p>
      ${web?`<a href="${esc(ref)}CREDITS.md" target="_blank" rel="noopener noreferrer">Credits and contributors</a> &middot;
      <a href="${esc(ref)}RELEASE_NOTES.md" target="_blank" rel="noopener noreferrer">Release notes</a>`:"See CREDITS.md and RELEASE_NOTES.md in the engine folder."}
      ${up}<p><a id="openupdates" href="#@settings/updates">Settings &gt; Updates</a></p></div>`;
}
async function post(url, body){
  const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json","X-Dashboard":"1"},body:JSON.stringify(body||{})});
  return r.json();
}
// Keep the controls and any in-flight request alive while navigating away from Settings.
const panel=document.createElement("div");
export async function showUpdates(host){
  host.replaceChildren(panel);
  if(panel.hasChildNodes()) return;
  panel.textContent="Reading installed version...";
  try{U=await (await fetch("/api/update")).json(); backupChoice=U.backup_personal!==false;}
  catch{panel.textContent="Could not read update status. Reload the dashboard to retry."; return}
  renderUpdates();
}
function renderUpdates(){
  panel.innerHTML=updateBox();
  const $=s=>panel.querySelector(s);
  const msg=$("#updmsg");
  const check=$("#updcheck");
  const sel=$("#updsrc"); // changing the source never touches the network; it just forgets the old check
  const backup=$("#updbackup");
  if(sel) sel.onchange=()=>{ srcChoice=sel.value==="release"?"release":"main"; U=null; renderUpdates(); $("#updsrc").focus(); };
  if(backup) backup.onchange=async()=>{
    const on=backup.checked;
    backup.disabled=true; check.disabled=true; if(sel) sel.disabled=true; if(apply) apply.disabled=true;
    let message="Backup preference saved.";
    try{const r=await post("/api/settings",{update_backup:on});
      if(r.error||!r.values||r.values.update_backup!==on) throw Error(r.error||"Unexpected answer from the dashboard.");
      backupChoice=on;
    }catch(e){message="Not saved: "+e;}
    renderUpdates(); $("#updbackup").focus(); $("#updmsg").textContent=message;
  };
  if(check) check.onclick=async()=>{ check.disabled=true; if(sel) sel.disabled=true; if(backup) backup.disabled=true; if(apply) apply.disabled=true; if(msg) msg.textContent="Checking GitHub..."; let err="";
    try{const r=await post("/api/update/check",{source:srcChoice}); if(r&&typeof r.git==="boolean") {U=r; backupChoice=r.backup_personal!==false;} else err=(r&&(r.error||r.message))||"Unexpected answer from the dashboard.";}catch(e){err="Could not check: "+e;}
    renderUpdates(); const m=$("#updmsg"); if(m&&err) m.textContent=err; };
  const apply=$("#updapply");
  if(apply) apply.onclick=async()=>{
    const zip=!!(U&&U.git===false);
    const personal=backupChoice;
    if(!confirm(zip?`${personal?"Back up and update":"Update without a new personal backup"} the engine from ${srcChoice==="release"?"the latest release tag":"the latest main snapshot"} now?\n\n${personal?"Your personal files and the engine files being replaced are backed up first.":"Personal backup is off; rollback copies of replaced engine files are still saved."} Existing files in my-notes, settings.json, keys.env, your scripts and your videos are not overwritten, nothing is deleted, and setup_check.py --fix runs afterwards.`
      :`${personal?"Make a personal backup and update":"Update without a new personal backup"} the engine now?\n\nThis will run git pull --ff-only and setup_check.py --fix. It will NOT touch my-notes, settings.json, keys.env, or your videos.`)) return;
    apply.disabled=true; check.disabled=true; if(sel) sel.disabled=true; if(backup) backup.disabled=true; if(msg) msg.textContent=personal?"Backing up and updating... this can take a few minutes.":"Updating... personal backup skipped. This can take a few minutes.";
    const paths=r=>[r&&r.backup&&r.backup.path?`Backup: <code>${esc(r.backup.path)}</code>.`:"",r&&r.overwrite_backup&&r.overwrite_backup.path?`Replaced-files backup: <code>${esc(r.overwrite_backup.path)}</code>.`:""].filter(Boolean).join(" ");
    try{const r=await post("/api/update/apply",{confirm:true,backup_personal:personal,...(zip?{source:srcChoice}:{})});
      if(r&&r.ok&&r.updated){
        try{const c=await post("/api/update/check",zip?{source:srcChoice}:{}); if(c&&typeof c.git==="boolean") {U=c; backupChoice=c.backup_personal!==false;}}catch(e){}
        renderUpdates(); const m=$("#updmsg");
        if(m) m.innerHTML=`Updated. ${personal?"":"Personal backup skipped. "}${paths(r)} Restart the dashboard to use the new version.${r.setup_fix&&r.setup_fix.ok===false?" setup_check.py found items still needing attention (run <code>python setup_check.py</code> to see them).":""}`;
        return; }
      const m=$("#updmsg");
      if(r&&r.ok&&!r.updated){ if(m) m.textContent=r.message||"Already up to date."; }
      else if(m) m.innerHTML=esc((r&&(r.error||r.message))||"Update failed.")+" "+paths(r);
    }catch(e){ const m=$("#updmsg"); if(m) m.textContent="Update failed: "+e; }
    apply.disabled=false; check.disabled=false; if(sel) sel.disabled=false; if(backup) backup.disabled=false;
  };
}
// a dialog (tools/dash/dialog.js): focus in, Tab kept inside, Esc closes, focus back to the Help button
const help=dialog($("#help"),{box:$("#help>div"),labelledby:"helph",focus:"#helpclose",back:()=>$("#helpbtn")});
$("#helpbtn").onclick=()=>{ $("#helpbody").innerHTML=body(); help.open();
  $("#openupdates").onclick=e=>{
    help.close();
    const tab=$('[data-to="s-updates"]');
    if(tab){e.preventDefault(); tab.click(); tab.focus();}
  };
};
$("#helpclose").onclick=()=>help.close();
$("#help").onclick=e=>{if(e.target.id==="help") help.close()};
fetch("/api/version").then(r=>r.ok?r.json():null).then(v=>{
  if(!v) return; V=v;
  $("#ver").textContent=v.commit?`${v.commit}${v.date?" · "+v.date:""}`:v.version||"";
  $("#ver").title="The engine's version"+(v.behind?`: ${v.behind} newer on GitHub (as of your last fetch)`:"");
  $("#helpbtn").classList.toggle("up",!!v.behind);
}).catch(()=>{});
