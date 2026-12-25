// Help and version: the rail's Help button opens a box with the guides and which engine this is; a small
// version line sits under Settings. GET /api/version (tools/dashboard.py version_info()) only reads local git:
// "an update is waiting" means the upstream the user last fetched is ahead, and nothing is ever fetched from here.

import {$, esc} from "./core.js";

let V=null;
const GUIDES=[["START_HERE.md","Start here","what to install and your first video"],["TUTORIAL.md","Tutorial","a whole video, step by step"],
  ["README.md","README","what the engine does and every command"],["CLAUDE.md","Project guide","the workflow, house style and file map"]];
function body(){
  const web=V&&V.web, ref=web?`${web}/blob/HEAD/`:"";
  const ver=!V?"":V.commit?`Engine version <b>${esc(V.commit)}</b>${V.date?` from ${esc(V.date)}`:""}${V.version?` (${esc(V.version)})`:""}.`
    :V.version?`Engine version ${esc(V.version)}.`:"No version found (no git and no VERSION file).";
  const up=V&&V.behind?`<p style="margin:8px 0 0"><b style="color:var(--warn)">An update is waiting:</b> ${V.behind} newer commit${V.behind===1?"":"s"}
    on GitHub (as of your last fetch). Ask the assistant to update, or run <code>git pull</code>; your notes, settings and videos aren't touched.</p>`:"";
  return `<p class="note" style="margin:0">The guides are in the engine's folder; ${web?"these open them on GitHub.":"open them from there."}</p>
    <ul>${GUIDES.map(([f,n,d])=>`<li>${web?`<a href="${esc(ref+f)}" target="_blank" rel="noopener noreferrer">${esc(n)}</a>`:`<b>${esc(n)}</b> (<code>${esc(f)}</code>)`}: ${esc(d)}</li>`).join("")}
      ${web?`<li><a href="${esc(web)}" target="_blank" rel="noopener noreferrer">The GitHub page</a>: issues, the roadmap and new versions</li>`:""}</ul>
    <p class="note" style="margin:6px 0 0">Stuck? Ask the assistant in plain words; it can run every step for you. Keyboard shortcuts: press <kbd>?</kbd>.</p>
    <div class="hv">${ver}${up}</div>`;
}
function open(){ $("#helpbody").innerHTML=body(); $("#help").style.display="flex"; $("#helpclose").focus() }
function close(){ $("#help").style.display="none"; $("#helpbtn").focus() }
$("#helpbtn").onclick=open;
$("#helpclose").onclick=close;
$("#help").onclick=e=>{if(e.target.id==="help") close()};
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&$("#help").style.display==="flex"){e.stopPropagation(); close()}},true);
fetch("/api/version").then(r=>r.ok?r.json():null).then(v=>{
  if(!v) return; V=v;
  $("#ver").textContent=v.commit?`${v.commit}${v.date?" · "+v.date:""}`:v.version||"";
  $("#ver").title="The engine's version"+(v.behind?`: ${v.behind} newer on GitHub (as of your last fetch)`:"");
  $("#helpbtn").classList.toggle("up",!!v.behind);
}).catch(()=>{});
