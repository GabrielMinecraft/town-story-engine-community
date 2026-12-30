// Keyboard shortcuts (the ? box lists them) and the beat they act on.

import {S, $, smooth} from "./core.js";
import {reveal} from "./video.js";
import {dialog, dialogOpen} from "./dialog.js";

// the ? box is a dialog (tools/dash/dialog.js): Esc or ? closes it, and focus goes back to where it was
const keysD=dialog($("#keys"),{box:$("#keys>div"),labelledby:"keysh",focus:"#keysclose"});
$("#keysbtn").onclick=()=>keysD.open();
$("#keysclose").onclick=()=>keysD.close();

function selectBeat(i,near,dir){                    // near: scroll only as far as needed; dir: skip filtered-out beats
  const els=[...document.querySelectorAll(".beat")]; if(!els.length) return;
  i=Math.max(0,Math.min(els.length-1,i));
  if(dir) while(els[i]&&els[i].style.display==="none") i+=dir;
  if(!els[i]||els[i].style.display==="none") return;
  S.curBeat=i;
  els.forEach((e,k)=>e.classList.toggle("cur",k===i));
  document.querySelectorAll(".bstrip i").forEach(s=>s.classList.toggle("cur",s.dataset.sb===els[i].dataset.bi));
  reveal(els[i]).scrollIntoView({behavior:smooth(),block:near?"nearest":"center"});
}
function stepVideo(d){
  if(!S.shown.length) return;
  const k=S.shown.findIndex(v=>v.name===S.current);
  const n=S.shown[k<0?(d>0?0:S.shown.length-1):Math.max(0,Math.min(S.shown.length-1,k+d))];
  if(n&&n.name!==S.current) location.hash=n.name;
}
document.addEventListener("keydown",e=>{
  if(e.defaultPrevented) return;                       // a control took the key (role="button", an idea row)
  const t=e.target, typing=t.closest&&t.closest("input,textarea,select");
  if(typing){
    if(e.key==="Escape") t.blur();
    if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)&&t.tagName==="TEXTAREA"){
      const btn=t.parentElement.querySelector("button"); if(btn){e.preventDefault(); btn.click()}}
    return;
  }
  if(e.ctrlKey||e.metaKey||e.altKey) return;
  if(keysD.isOpen()){if(e.key==="?"){keysD.close(); e.preventDefault()} return}   // (Esc: dialog.js)
  if(dialogOpen()) return;                              // the picture viewer, Help, the player: their own keys
  const k=e.key;
  if(k==="?"){keysD.open(); e.preventDefault(); return}
  if(k==="Enter"&&t.closest&&t.closest("a,button,summary,[role=button],video,audio")) return;   // Enter presses that, not the beat
  if(k==="/"){e.preventDefault(); $("#lq").focus(); $("#lq").select(); return}
  if(k==="j"||k==="J"){stepVideo(1); return}
  if(k==="k"||k==="K"){stepVideo(-1); return}
  if(k==="h"||k==="H"){location.hash=""; return}
  if(!S.current) return;
  if(k==="]"){selectBeat(S.curBeat==null?0:S.curBeat+1,false,1); return}
  if(k==="["){selectBeat(S.curBeat==null?0:S.curBeat-1,false,-1); return}
  if(k==="Enter"&&S.curBeat!=null){const b=document.querySelectorAll(".beat")[S.curBeat], p=b&&b.querySelector("[data-play]"); if(p){e.preventDefault(); p.click()} return}
  if((k==="r"||k==="R")&&S.curBeat!=null){const b=document.querySelectorAll(".beat")[S.curBeat], r=b&&b.querySelector("[data-redo]"); if(r&&!r.disabled) r.click(); return}
  if(k==="c"||k==="C"){const b=$("#checkbtn"); if(b&&!b.disabled){b.click(); const s=b.closest("section"); if(s) reveal(s).scrollIntoView({behavior:smooth()})} return}
  if(k==="t"||k==="T"){const b=$("#atbtn"); if(b){e.preventDefault(); b.click()} return}
  if(k==="n"||k==="N"){
    e.preventDefault();
    const b=S.curBeat!=null&&document.querySelectorAll(".beat")[S.curBeat];
    if(b){reveal(b); const box=b.querySelector(".addnote"); box.style.display="flex"; box.querySelector("textarea").focus(); return}
    const g=$("#gnote"); if(g){reveal(g); g.focus(); g.scrollIntoView({behavior:smooth(),block:"center"})}
  }
});
$("#keys").onclick=e=>{if(e.target.id==="keys") keysD.close()};

export {selectBeat, stepVideo};
