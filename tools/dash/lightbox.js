// The picture viewer: click a frame or sheet to see it big, arrows to step through. A dialog (tools/dash/dialog.js):
// focus moves in, Tab stays inside, Esc closes and focus goes back to the picture that opened it.

import {S, $} from "./core.js";
import {dialog} from "./dialog.js";

function lbShow(){const cap=S.caps[S.gi]||"", src=S.gallery[S.gi]||"";
  $("#lbimg").src=src; $("#lbcap").textContent=cap;
  // the caption when there is one, else the picture's file name (a sheet's name says what it is)
  let file=src.split("?")[0].split("/").pop()||"picture";
  try{file=decodeURIComponent(file)}catch(e){}        // a stray % in a file name: keep it as it is
  $("#lbimg").alt=cap||file}
const lb=dialog($("#lb"),{label:"Picture viewer", focus:()=>S.gallery.length>1?$("#lbnext"):$("#lbclose"),
  onClose:()=>{S.caps=[]; if(S.current) S.gallery=[...document.querySelectorAll(".sheets img")].map(i=>i.src)}});
function openLb(i){S.gi=i;lbShow();
  $("#lbprev").style.display=$("#lbnext").style.display=S.gallery.length>1?"":"none";
  lb.open()}
function step(d){S.gi=(S.gi+d+S.gallery.length)%S.gallery.length;lbShow()}
$("#lb").onclick=()=>lb.close();                   // a click anywhere else closes it
$("#lbprev").onclick=e=>{e.stopPropagation();step(-1)};$("#lbnext").onclick=e=>{e.stopPropagation();step(1)};
$("#lbclose").onclick=e=>{e.stopPropagation();lb.close()};
document.addEventListener("keydown",e=>{if(!lb.isOpen())return;
  if(e.key==="ArrowLeft")step(-1); if(e.key==="ArrowRight")step(1)});

export {openLb, lb};
