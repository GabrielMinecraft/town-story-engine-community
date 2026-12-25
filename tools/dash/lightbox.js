// The picture viewer: click a frame or sheet to see it big, arrows to step through.

import {S, $} from "./core.js";

function lbShow(){const cap=S.caps[S.gi]||"", src=S.gallery[S.gi]||"";
  $("#lbimg").src=src; $("#lbcap").textContent=cap;
  // the caption when there is one, else the picture's file name (a sheet's name says what it is)
  let file=src.split("?")[0].split("/").pop()||"picture";
  try{file=decodeURIComponent(file)}catch(e){}        // a stray % in a file name: keep it as it is
  $("#lbimg").alt=cap||file}
function openLb(i){S.gi=i;lbShow();$("#lb").style.display="flex";
  $("#lbprev").style.display=$("#lbnext").style.display=S.gallery.length>1?"":"none"}
function step(d){S.gi=(S.gi+d+S.gallery.length)%S.gallery.length;lbShow()}
$("#lb").onclick=()=>{$("#lb").style.display="none"; S.caps=[];
  if(S.current) S.gallery=[...document.querySelectorAll(".sheets img")].map(i=>i.src)};

$("#lbprev").onclick=e=>{e.stopPropagation();step(-1)};$("#lbnext").onclick=e=>{e.stopPropagation();step(1)};
document.addEventListener("keydown",e=>{if($("#lb").style.display!=="flex")return;
  if(e.key==="Escape")$("#lb").click(); if(e.key==="ArrowLeft")step(-1); if(e.key==="ArrowRight")step(1)});

export {openLb};
